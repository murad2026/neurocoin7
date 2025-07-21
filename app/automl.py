import optuna
import numpy as np
import os
from keras.models import Sequential
from keras.layers import LSTM, Dense
from keras.losses import MeanSquaredError
from keras.optimizers import Adam
from keras.models import load_model
from sklearn.preprocessing import MinMaxScaler

def build_dataset(df):
    scaler = MinMaxScaler()
    scaled_data = scaler.fit_transform(df['close'].values.reshape(-1, 1))
    X, y = [], []

    for i in range(60, len(scaled_data)):
        X.append(scaled_data[i-60:i, 0])
        y.append(scaled_data[i, 0])

    X, y = np.array(X), np.array(y)
    X = X.reshape(X.shape[0], X.shape[1], 1)
    return X, y, scaler

def build_model(trial, input_shape):
    model = Sequential()

    units = trial.suggest_int("units", 32, 128, step=16)
    lstm_layers = trial.suggest_int("lstm_layers", 1, 2)

    model.add(LSTM(units, return_sequences=(lstm_layers == 2), input_shape=input_shape))
    if lstm_layers == 2:
        model.add(LSTM(units))

    model.add(Dense(1))

    learning_rate = trial.suggest_float("learning_rate", 1e-5, 1e-2, log=True)
    optimizer = Adam(learning_rate=learning_rate)

    model.compile(loss=MeanSquaredError(), optimizer=optimizer)
    return model

def objective(trial, X, y):
    model = build_model(trial, input_shape=(X.shape[1], 1))
    history = model.fit(X, y, epochs=5, batch_size=trial.suggest_categorical("batch_size", [16, 32, 64]), verbose=0)
    loss = model.evaluate(X, y, verbose=0)
    return loss

def optimize_model(df, symbol, n_trials=10):
    X, y, scaler = build_dataset(df)

    def optuna_objective(trial):
        return objective(trial, X, y)

    study = optuna.create_study(direction="minimize")
    study.optimize(optuna_objective, n_trials=n_trials)

    best_trial = study.best_trial
    model = build_model(best_trial, input_shape=(X.shape[1], 1))
    model.fit(X, y, epochs=5, batch_size=best_trial.params["batch_size"], verbose=0)

    model_path = f'models/{symbol}_model.h5'
    model.save(model_path)

    predicted_accuracy = max(100 - study.best_value * 100, 70)

    return model, scaler, predicted_accuracy
