from src.processing import DataProcessor


def main():
    dp = DataProcessor(data_dir='data')

    print('1. Загрузка данных...')
    dp.load_orders('payments_processed.csv')

    print('2. Предобработка...')
    df = dp.preprocess()
    print(f'   Строк после очистки: {len(df)}')

    print('3. Профиль пользователя...')
    profile = dp.build_profile()
    print(f'   Пользователей: {len(profile)}')

    print('4. Retention по сегментам...')
    for col in ['first_event_type', 'first_device', 'first_region']:
        print(f'\n--- {col} ---')
        print(dp.retention_by(col).head(10))

    print('\n5. Проверка гипотез...')
    print(dp.check_hypotheses())

    print('\n6. Корреляционный анализ...')
    print(dp.correlation_analysis().round(2))

    print('\n7. Сегментный корреляционный анализ...')
    print(dp.segment_correlation().round(2))

    print('\n=== ИТОГОВЫЙ ОТЧЁТ ===')
    print(f'Пользователей: {len(profile)}')
    print(f'Доля 2+ заказов: {profile["is_two"].mean() * 100:.2f}%')
    print(f'Средняя выручка с заказа: {df["revenue_rub"].mean():.2f} руб.')
    print(f'Медиана выручки (1 заказ): {profile[profile["is_two"] == 0]["avg_revenue_rub"].median():.2f} руб.')
    print(f'Медиана выручки (2+): {profile[profile["is_two"] == 1]["avg_revenue_rub"].median():.2f} руб.')


if __name__ == '__main__':
    main()
