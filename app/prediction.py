import pandas as pd
import numpy as np



def get_optimal_entry_window(df):
    df['open_time'] = pd.to_datetime(df['open_time'], unit='ms')
    df['hour'] = df['open_time'].dt.hour
    
    hourly_stats = df.groupby('hour').agg({
        'volume': 'mean',
        'close': lambda x: np.std(x)
    }).rename(columns={'close': 'price_volatility'}).reset_index()

    optimal_hour_row = hourly_stats.sort_values(
        by=['price_volatility', 'volume'],
        ascending=[True, False]
    ).iloc[0]

    optimal_hour = int(optimal_hour_row['hour'])
    optimal_volume = float(optimal_hour_row['volume'])
    volatility = float(optimal_hour_row['price_volatility'])

    return optimal_hour, optimal_volume, volatility
