import os, sys, pickle, numpy as np
import pandas as pd
from sklearn.metrics import classification_report, accuracy_score
sys.path.insert(0, './models/src')
from processing import load_tranffic_data
from model import LSTMMultiClassifier

state_path = './models/save_models/pipeline_state.pkl'
model_path = './models/save_models/hybrid_prophet_lstm.keras'

with open(state_path, "rb") as f:
    state = pickle.load(f)
    
prophet_ext = state["prophet_extractor"]
preprocessor = state["preprocessor"]
lstm_model = LSTMMultiClassifier.load_from_file(model_path)

df_test = load_tranffic_data('./data/sample.csv')
y_hat_test = prophet_ext.predict_for_future(df_test["date_time"])
df_processed = preprocessor.prepare_features(df_test, y_hat_test, is_train=False)
X_test_scaled, y_test_raw = preprocessor.transform_scale(df_processed)

test_dataset = preprocessor.create_tf_dataset(X_test_scaled, y_test_raw, batch_size=32, shuffle=False)
y_prob = lstm_model.model.predict(test_dataset)
y_pred = np.argmax(y_prob, axis=1)

y_test_true = y_test_raw[14:] # lookback=14

print("Accuracy:", accuracy_score(y_test_true, y_pred))
print(classification_report(y_test_true, y_pred, target_names=["0: Vắng", "1: Bình thường", "2: Tắc đường"]))
