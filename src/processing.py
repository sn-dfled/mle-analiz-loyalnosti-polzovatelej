import os
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from phik import phik_matrix

load_dotenv()


class DataProcessor:
    """Загрузка, предобработка и анализ данных Яндекс Афиши."""

    def __init__(self, data_dir: str = 'data'):
        self.data_dir = data_dir
        self.df: pd.DataFrame | None = None
        self.profile: pd.DataFrame | None = None

    # ---------- Загрузка ----------

    def load_orders(self, filename: str = 'payments_processed.csv') -> pd.DataFrame:
        path = os.path.join(self.data_dir, filename)
        self.df = pd.read_csv(path)
        return self.df

    def load_rates(self, filename: str = 'final_tickets_tenge_df.csv') -> pd.DataFrame:
        path = os.path.join(self.data_dir, filename)
        return pd.read_csv(path)

    # ---------- Предобработка ----------

    def preprocess(self) -> pd.DataFrame:
        df = self.df.copy()

        # типы
        df['order_dt'] = pd.to_datetime(df['order_dt'])
        df['order_ts'] = pd.to_datetime(df['order_ts'])
        df['days_since_prev'] = df['days_since_prev'].astype('Int64')

        # курсы тенге
        rates = self.load_rates()
        rates['data'] = pd.to_datetime(rates['data'])
        rates['rate_rub'] = rates['curs'] / rates['nominal']  # руб. за 1 тенге
        df = df.merge(
           rates[['data', 'rate_rub']],
           left_on='order_dt',
           right_on='data',
           how='left'
        )
        df['revenue_rub'] = np.where(
            df['currency_code'] == 'kzt',
            df['revenue'] * df['rate_rub'],
            df['revenue']
        )

        # возвраты
        df = df[df['revenue_rub'] > 0].copy()

        # выбросы по 99-му перцентилю
        q99 = df['revenue_rub'].quantile(0.99)
        df = df[df['revenue_rub'] <= q99].copy()

        # неявные дубликаты
        key_cols = ['user_id', 'order_ts', 'event_id']
        df = df.drop_duplicates(subset=key_cols)

        self.df = df.reset_index(drop=True)
        return self.df

    # ---------- Профиль пользователя ----------

    def build_profile(self) -> pd.DataFrame:
        df = self.df.sort_values(['user_id', 'order_ts'])
        profile = df.groupby('user_id').agg(
            first_order_dt=('order_dt', 'min'),
            last_order_dt=('order_dt', 'max'),
            first_device=('device_type_canonical', 'first'),
            first_region=('region_name', 'first'),
            first_event_type=('event_type_main', 'first'),
            total_orders=('order_id', 'count'),
            avg_revenue_rub=('revenue_rub', 'mean'),
            avg_days_between=('days_since_prev', 'mean'),
        ).reset_index()
        profile['is_two'] = (profile['total_orders'] >= 2).astype(int)
        self.profile = profile
        return profile

    # ---------- Retention и гипотезы ----------

    def retention_by(self, column: str) -> pd.DataFrame:
        res = (
            self.profile.groupby(column)['is_two']
            .agg(['count', 'mean'])
            .sort_values('mean', ascending=False)
        )
        res['mean'] = (res['mean'] * 100).round(2)
        return res

    def check_hypotheses(self) -> dict:
        p = self.profile
        sport = p[p['first_event_type'] == 'спорт']['is_two'].mean() * 100
        concert = p[p['first_event_type'] == 'концерты']['is_two'].mean() * 100

        top_regions = p['first_region'].value_counts().head(5).index
        top = p[p['first_region'].isin(top_regions)]['is_two'].mean() * 100
        other = p[~p['first_region'].isin(top_regions)]['is_two'].mean() * 100

        return {
            'hypothesis_1': {'sport': round(sport, 2), 'concert': round(concert, 2),
                             'confirmed': sport > concert},
            'hypothesis_2': {'top_regions': round(top, 2), 'other': round(other, 2),
                             'confirmed': top > other},
        }

    # ---------- Корреляционный анализ ----------

    def correlation_analysis(self) -> pd.DataFrame:
        cols = ['total_orders', 'avg_revenue_rub', 'avg_days_between',
                'first_event_type', 'first_device', 'first_region']
        return self.profile[cols].phik_matrix(
            interval_cols=['total_orders', 'avg_revenue_rub', 'avg_days_between']
        )

    def segment_correlation(self) -> pd.DataFrame:
        def get_segment(n):
            if n == 1:
                return '1 заказ'
            if n == 2:
                return '2 заказа'
            if 3 <= n <= 4:
                return '3-4 заказа'
            return '5+ заказов'

        self.profile['order_segment'] = self.profile['total_orders'].apply(get_segment)
        cols = ['order_segment', 'avg_revenue_rub', 'avg_days_between',
                'first_event_type', 'first_device', 'first_region']
        return self.profile[cols].phik_matrix(
            interval_cols=['avg_revenue_rub', 'avg_days_between']
        )