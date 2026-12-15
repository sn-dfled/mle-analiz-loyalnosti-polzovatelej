import pandas as pd
from sqlalchemy import create_engine

# 1. Данные для подключения
db_config = {
    'user': 'praktikum_student',
    'pwd': 'Sdf4$2;d-d30pp',
    'host': 'rc1e-oa2gp4mf9egcsq5k.mdb.yandexcloud.net',
    'port': 6432,
    'db': 'data-analyst-afisha'
}

# 2. Строка подключения (с явным указанием psycopg2)
connection_string = 'postgresql+psycopg2://{}:{}@{}:{}/{}'.format(
    db_config['user'],
    db_config['pwd'],
    db_config['host'],
    db_config['port'],
    db_config['db'],
)

# 3. Создаём соединение
engine = create_engine(connection_string)

# 4. Запрос (пока простой — для проверки подключения)
query = '''
WITH set_config_precode AS (
  SELECT set_config('synchronize_seqscans', 'off', true)
)
SELECT 
  p.user_id,
  p.device_type_canonical,
  p.order_id,
  p.created_dt_msk AS order_dt,
  p.created_ts_msk AS order_ts,
  p.currency_code,
  p.revenue,
  p.tickets_count,
  p.created_dt_msk::date - LAG(p.created_dt_msk::date) OVER (
    PARTITION BY p.user_id 
    ORDER BY p.created_dt_msk
  ) AS days_since_prev,
  p.event_id,
  e.event_name_code AS event_name,
  e.event_type_main,
  p.service_name,
  r.region_name,
  c.city_name
FROM afisha.purchases p
LEFT JOIN afisha.events e ON p.event_id = e.event_id
LEFT JOIN afisha.city c ON e.city_id = c.city_id
LEFT JOIN afisha.regions r ON c.region_id = r.region_id
WHERE p.device_type_canonical IN ('mobile', 'desktop')
  AND e.event_type_main != 'фильм'
ORDER BY p.user_id
LIMIT 10
'''
# 5. Выгружаем в датафрейм
df = pd.read_sql_query(query, con=engine)

print(df.head())

df.to_csv('../data/payments_processed.csv', index=False)