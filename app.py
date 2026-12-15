from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

from models import Base, BetsConditions, DenyBets, MyBets, DenyLotNameParts, MailHistory

load_dotenv()

# Конфигурация Flask
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'  # Замените на свой ключ

# Настройки подключения к БД (из main.py)
url = URL.create('postgresql+psycopg2', username='postgres', password=os.environ.get('db_pass'), host='localhost', database='items')
engine = create_engine(url)
SessionLocal = sessionmaker(bind=engine)

# Путь к папке с изображениями
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'imgs', 'item_icons')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


# Словарь моделей для админки
MODELS = {
    str(MyBets.__table__): MyBets,
    str(BetsConditions.__table__): BetsConditions,
    str(DenyBets.__table__): DenyBets,
    str(DenyLotNameParts.__table__): DenyLotNameParts,
    str(MailHistory.__table__): MailHistory,
}


# Класс для представления модели в шаблоне
class ModelAdmin:
    def __init__(self, model_class):
        self.model = model_class
        self.table_name = model_class.__tablename__
        # Получаем колонки и их типы (простая реализация)
        self.columns = []
        for col in model_class.__table__.columns:
            self.columns.append({
                'name': col.name,
                'type': str(col.type),
                'primary_key': col.primary_key
            })

# Создаём экземпляры для каждой модели
ADMIN_MODELS = {name: ModelAdmin(cls) for name, cls in MODELS.items()}


@app.route('/')
def index():
    """Главная страница со списком таблиц"""
    return render_template('index.html', models=ADMIN_MODELS)


@app.route('/table/<table_name>')
def view_table(table_name):
    """Просмотр записей в таблице"""
    if table_name not in MODELS:
        return "Таблица не найдена", 404
    
    session = SessionLocal()
    try:
        model_class = MODELS[table_name]
        
        # Получаем возможные значения для поля serv (если оно есть)
        serv_values = ['К', 'Ф', 'М']
        
        # Получаем текущий фильтр
        selected_serv = request.args.get('serv')
        
        # Формируем запрос с учетом фильтра
        query = session.query(model_class)
        if selected_serv:
            query = query.filter(model_class.serv == selected_serv)
            
        records = query.all()
        
        # Получаем колонки
        columns = []
        for col in model_class.__table__.columns:
            columns.append(col.name)
            
        return render_template('view_table.html', 
                            table_name=table_name,
                            records=records,
                            columns=columns,
                            admin_model=ADMIN_MODELS[table_name],
                            serv_values=serv_values,
                            selected_serv=selected_serv)
    finally:
        session.close()


@app.route('/edit/<table_name>/<int:record_id>', methods=['GET', 'POST'])
def edit_record(table_name, record_id):
    """Редактирование записи"""
    if table_name not in MODELS:
        return "Таблица не найдена", 404
    
    # Получаем параметр фильтра
    selected_serv = request.args.get('serv')
    
    session = SessionLocal()
    try:
        model_class = MODELS[table_name]
        record = session.query(model_class).filter_by(id=record_id).first()
        
        if not record:
            return "Запись не найдена", 404
        
        # Получаем колонки
        columns = []
        for col in model_class.__table__.columns:
            columns.append(col.name)
            
        if request.method == 'POST':
            # Обновляем поля из формы
            for col_name in columns:
                if col_name == 'id':  # ID не меняем
                    continue
                    
                value = request.form.get(col_name)
                
                # Получаем тип колонки
                column_type_obj = model_class.__table__.columns[col_name].type
                
                # Обработка boolean полей
                if hasattr(column_type_obj, '__class__') and 'Boolean' in str(column_type_obj.__class__.__name__):
                    record.__setattr__(col_name, value == 'on')
                # Обработка числовых полей (NUMERIC, INTEGER)
                elif 'Numeric' in str(type(column_type_obj)) or 'Integer' in str(type(column_type_obj)):
                    try:
                        if value is None or value == '':
                            record.__setattr__(col_name, None)
                        else:
                            # Проверяем наличие точки для определения float
                            if '.' in str(value):
                                record.__setattr__(col_name, float(value))
                            else:
                                record.__setattr__(col_name, int(value))
                    except (ValueError, TypeError):
                        pass  # Оставляем старое значение при ошибке
                # Обработка строковых полей и остальных типов
                else:
                    record.__setattr__(col_name, value)
            
            session.commit()
            
            # Сохраняем параметр фильтра при перенаправлении
            params = {}
            if selected_serv:
                params['serv'] = selected_serv
            
            return redirect(url_for('view_table', table_name=table_name, **params) if params else url_for('view_table', table_name=table_name))
        
        # GET-запрос - передаем параметр фильтра в шаблон
        return render_template('edit_record.html',
                            table_name=table_name,
                            record=record,
                            columns=columns,
                            selected_serv=selected_serv)
    finally:
        session.close()


@app.route('/delete/<table_name>/<int:record_id>', methods=['POST'])
def delete_record(table_name, record_id):
    """Удаление записи"""
    if table_name not in MODELS:
        return "Таблица не найдена", 404
    
    session = SessionLocal()
    try:
        model_class = MODELS[table_name]
        record = session.query(model_class).filter_by(id=record_id).first()
        
        if record:
            session.delete(record)
            session.commit()
    
        return redirect(url_for('view_table', table_name=table_name))
    finally:
        session.close()


@app.route('/static/imgs/item_icons/<filename>')
def serve_icon(filename):
    """Отдача изображений"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True)