from flask import Flask, render_template, request, redirect, url_for, flash
from sqlalchemy import create_engine, URL, select, func, update
from sqlalchemy.orm import sessionmaker
from models import Base, BetsConditions, MyBets, DenyBets, DenyLotNameParts, MailHistory
from dotenv import load_dotenv
import os

load_dotenv()

url = URL.create('postgresql+psycopg2', username='postgres', password=os.environ.get('db_pass'), host='localhost', database='items')
engine = create_engine(url)
session_factory = sessionmaker(engine)

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Для сообщений flash

# Модель для админки
TABLES = {
    'bets_conditions': BetsConditions,
    'my_bets': MyBets,
    'deny_bets': DenyBets,
    'deny_lot_name_parts': DenyLotNameParts,
    'mail_history': MailHistory
}

# Поля для сортировки (только числовые и datetime)
SORTABLE_FIELDS = {
    'bets_conditions': ['avg_price', 'min_price', 'last_price', 'sold_count', 'max_bet_price', 'max_percent'],
    'my_bets': ['avg_price', 'bet', 'buy'],
    'deny_bets': [],  # Только текстовые поля, не сортируем
    'deny_lot_name_parts': [],
    'mail_history': ['price', 'count']
}

# Допустимые значения для serv
SERV_VALUES = ['К', 'Ф', 'М']

MAIL_VALUES = ['sold', 'win']

@app.route('/')
def index():
    return redirect(url_for('table_view', table_name='bets_conditions'))

@app.route('/inv')
def inv():
    return render_template('inv.html')

@app.route('/log')
def log():
    with open(os.environ.get('log_path'), 'r', encoding='cp1251', errors="replace") as file:
        # for line in file:
        content = file.read()

    return render_template('logs.html', content=content)


@app.route('/table/<table_name>', methods=['GET', 'POST'])
def table_view(table_name):
    if table_name not in TABLES:
        flash(f'Таблица {table_name} не найдена')
        return redirect(url_for('index'))
    
    model_class = TABLES[table_name]
    page = request.args.get('page', 1, type=int)
    per_page = 50
    offset = (page - 1) * per_page
    
    # Инициализация параметров фильтрации и сортировки
    search_term = request.form.get('search') or request.args.get('search', '')
    serv_filter = request.form.get('serv_filter') or request.args.get('serv_filter', '')
    sort_by = request.args.get('sort_by', '')
    sort_order = request.args.get('sort_order', 'asc')
    mail_filter = request.form.get('mail_filter') or request.args.get('mail_filter', '')

    # Boolean-фильтры для таблицы bets_conditions
    bet_deny_filter = request.form.get('bet_deny_filter') or request.args.get('bet_deny_filter', '')
    autosell_filter = request.form.get('autosell_filter') or request.args.get('autosell_filter', '')
    
    # Дополнительные параметры фильтрации по дате
    date_field_name = None
    date_start = None
    
    if table_name == 'mail_history':
        date_field_name = 'time'
        date_start_str = request.form.get('date_start') or request.args.get('date_start', '')
        if date_start_str:
            try:
                from datetime import datetime
                date_start = datetime.fromisoformat(date_start_str)
            except ValueError:
                pass
    
    session = session_factory()
    
    try:
        # Формируем запрос
        query = select(model_class)

        # Применяем фильтры
        
        # Поиск по name (если есть поле name)
        if hasattr(model_class, 'name') and search_term:
            query = query.where(func.lower(model_class.name).contains(search_term.lower()))
        
        # Фильтрация по serv (если есть поле)
        if hasattr(model_class, 'serv') and serv_filter in SERV_VALUES:
            query = query.where(model_class.serv == serv_filter)

        # Фильтрация по boolean полям для bets_conditions
        if table_name == 'bets_conditions':
            # bet_deny: '1' → true, '0' → false, '' → не фильтровать
            if bet_deny_filter in ['1', '0']:
                query = query.where(model_class.bet_deny == (bet_deny_filter == '1'))
            
        # autosell: аналогично
        if autosell_filter in ['1', '0']:
            query = query.where(model_class.autosell == (autosell_filter == '1'))

        # Фильтрация по mail_type (если есть поле)
        if hasattr(model_class, 'mail_type') and mail_filter in MAIL_VALUES:
            query = query.where(model_class.mail_type == mail_filter)
        
        # Сортировка (только для числовых и datetime полей)
        if sort_by and hasattr(model_class, sort_by):
            column = getattr(model_class, sort_by)
            
            # Проверяем тип поля
            try:
                # Для сортировки используем func.lower() только для строк
                # Сначала отдельная сортировка для max_bet_price (вместо значения в БД: min_price * max_percent)
                if column.name == 'max_bet_price':
                    if sort_order == 'desc':
                        query = query.order_by((model_class.min_price * model_class.max_percent).desc())
                    else:
                        query = query.order_by((model_class.min_price * model_class.max_percent).asc())
                else:
                    if sort_order == 'desc':
                        query = query.order_by(column.desc())
                    else:
                        query = query.order_by(column.asc())
            except Exception as e:
                print(f"Ошибка при сортировке: {e}")

        # Фильтрация по дате для BetsConditions
        if table_name == 'bets_conditions':
            query = query.order_by(model_class.updated_time.desc())

        # Фильтрация по дате для MyBets
        if table_name == 'my_bets':
            query = query.order_by(model_class.time)

                # Фильтрация по дате для MailHistory
        if table_name == 'mail_history':
            if date_start and hasattr(model_class, 'time'):
                query = query.where(model_class.time >= date_start).order_by(model_class.time.desc())
            else: 
                query = query.order_by(model_class.time.desc())
        
        # Пагинация
        results = session.execute(query.offset(offset).limit(per_page)).scalars().all()
        total_count = session.execute(select(func.count()).select_from(model_class)).scalar()
        
        # Получаем колонки модели для отображения в таблице
        columns = model_class.__table__.columns
        
        # Рассчитываем количество страниц
        total_pages = (total_count + per_page - 1) // per_page if total_count > 0 else 1
        
    finally:
        session.close()
    
    return render_template(
        'table.html',
        table_name=table_name,
        table_label=model_class.__tablename__,
        records=results,
        columns=columns,
        search_term=search_term,
        serv_filter=serv_filter,
        mail_filter=mail_filter,
        bet_deny_filter=bet_deny_filter,
        autosell_filter=autosell_filter,
        sort_by=sort_by,
        sort_order=sort_order,
        current_page=page,
        total_pages=total_pages,
        sortable_fields=SORTABLE_FIELDS[table_name],
        serv_values=SERV_VALUES,
        mail_values=MAIL_VALUES
    )


@app.route('/edit/<table_name>/<int:id>', methods=['GET', 'POST'])
def edit_record(table_name, id):
    if table_name not in TABLES:
        flash(f'Таблица {table_name} не найдена')
        return redirect(url_for('index'))
    
    model_class = TABLES[table_name]
    session = session_factory()
    
    try:
        record = session.get(model_class, id)
        if not record:
            flash('Запись не найдена')
            return redirect(url_for('table_view', table_name=table_name))
        
        if request.method == 'POST':
            # Получаем список полей для обновления
            for field in model_class.__table__.columns.keys():
                if field != 'id':  # ID менять нельзя
                    value = request.form.get(field)
                    
                    # Конвертируем значения в нужные типы
                    try:
                        column_type = type(getattr(model_class, field).type).__name__
                        print(column_type, field, value)
                        
                        
                        if column_type == 'Boolean':
                            setattr(record, field, bool(value))
                        elif value is None or value == '':
                            setattr(record, field, None)
                        elif column_type in ['Integer', 'Numeric', 'REAL']:
                            try:
                                setattr(record, field, float(value) if '.' in str(value) else int(value))
                            except ValueError:
                                # Если не удалось преобразовать в число, оставляем старое значение
                                pass
                        elif column_type == 'String':
                            setattr(record, field, value)
                        elif column_type == 'DateTime':
                            if value:
                                try:
                                    from datetime import datetime
                                    setattr(record, field, datetime.fromisoformat(value))
                                except ValueError:
                                    pass
                    
                    except Exception as e:
                        print(f"Ошибка при конвертации поля {field}: {e}")
            
            session.commit()
            flash('Запись успешно обновлена')
            return redirect(url_for('table_view', table_name=table_name))
        
        # Для GET-запроса просто возвращаем форму редактирования
        return render_template('edit.html', table_name=table_name, record=record)
    
    finally:
        session.close()

@app.route('/delete/<table_name>/<int:id>', methods=['POST'])
def delete_record(table_name, id):
    if table_name not in TABLES:
        flash(f'Таблица {table_name} не найдена')
        return redirect(url_for('index'))
    
    model_class = TABLES[table_name]
    session = session_factory()
    
    try:
        record = session.get(model_class, id)
        if record:
            session.delete(record)
            session.commit()
            flash('Запись удалена')
        else:
            flash('Запись не найдена')
    
    finally:
        session.close()
    
    return redirect(url_for('table_view', table_name=table_name))

@app.route('/deny_record/<int:id>', methods=['POST'])
def deny_record(id):
    # model_class = TABLES[table_name]
    session = session_factory()
    
    try:
        record = session.get(BetsConditions, id)
        if record:
            # session.delete(record)
            session.execute(update(BetsConditions).where(BetsConditions.id == id).values(bet_deny=True))
            session.add(DenyBets(name=record.name, color=record.color))
            session.commit()
            flash('Запись запрещена')
        else:
            flash('Запись не найдена')
    
    finally:
        session.close()
    
    return redirect(url_for('table_view', table_name='bets_conditions'))


@app.route('/add/<table_name>', methods=['GET', 'POST'])
def add_record(table_name):
    if table_name not in TABLES:
        flash(f'Таблица {table_name} не найдена')
        return redirect(url_for('index'))
    
    model_class = TABLES[table_name]
    session = session_factory()
    
    try:
        # Проверяем, что таблицы поддерживают добавление
        if table_name in ['deny_bets', 'deny_lot_name_parts']:
            if request.method == 'POST':
                # Создаем новую запись из формы
                new_record = model_class()
                
                for field in model_class.__table__.columns.keys():
                    if field != 'id':  # ID не задается при добавлении
                        value = request.form.get(field)
                        
                        # Конвертируем значения в нужные типы
                        try:
                            column_type = type(getattr(model_class, field).type).__name__
                            
                            if value is None or value == '':
                                setattr(new_record, field, None)
                            elif column_type == 'Boolean':
                                setattr(new_record, field, value == 'on' or value.lower() == 'true')
                            elif column_type in ['Integer', 'Numeric', 'REAL']:
                                try:
                                    setattr(new_record, field, float(value) if '.' in str(value) else int(value))
                                except ValueError:
                                    pass
                            elif column_type == 'String':
                                setattr(new_record, field, value)
                        
                        except Exception as e:
                            print(f"Ошибка при конвертации поля {field}: {e}")
                
                session.add(new_record)
                session.commit()
                flash('Запись успешно добавлена')
                return redirect(url_for('table_view', table_name=table_name))
            
            # Для GET-запроса просто возвращаем форму добавления
            return render_template('add.html', table_name=table_name, model_class=model_class)
        else:
            flash(f'Добавление записей недоступно для таблицы {table_name}')
            return redirect(url_for('table_view', table_name=table_name))
    
    finally:
        session.close()


if __name__ == '__main__':
    app.run(debug=True)
    # app.run(host="0.0.0.0", port=5000, debug=True)