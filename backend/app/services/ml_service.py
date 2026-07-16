import numpy as np
import pandas as pd
import math
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score
import logging

logger = logging.getLogger("shipops.ml_service")

# Categorical encoders
WEATHER_MAP = {"Sunny": 0, "Rainy": 1, "Foggy": 2, "Stormy": 3}
CARGO_MAP = {"General": 0, "Liquid": 1, "Reefer": 2, "Hazardous": 3}
CONGESTION_MAP = {"Low": 0, "Medium": 1, "High": 2}

class MLService:
    def __init__(self):
        self.rf_model = None
        self.dt_model = None
        self.lr_model = None
        self.metrics = {}
        self.is_trained = False
        
        # Self-train on initialization
        try:
            self.train_models()
        except Exception as e:
            logger.error(f"Error training machine learning models: {e}")

    def generate_synthetic_data(self, num_samples=3000):
        """Generates realistic voyage delay data with controlled correlations"""
        np.random.seed(42)
        
        weathers = np.random.choice(list(WEATHER_MAP.keys()), size=num_samples, p=[0.5, 0.25, 0.15, 0.1])
        distances = np.random.uniform(500, 12000, size=num_samples)
        cargo_types = np.random.choice(list(CARGO_MAP.keys()), size=num_samples, p=[0.6, 0.15, 0.15, 0.10])
        congestions = np.random.choice(list(CONGESTION_MAP.keys()), size=num_samples, p=[0.4, 0.4, 0.2])
        vessel_speeds = np.random.uniform(12, 24, size=num_samples)
        historical_delays = np.random.exponential(scale=6.0, size=num_samples) # Average historical delay ~6 hours
        
        data = []
        for i in range(num_samples):
            w_val = WEATHER_MAP[weathers[i]]
            c_val = CARGO_MAP[cargo_types[i]]
            cong_val = CONGESTION_MAP[congestions[i]]
            dist = distances[i]
            speed = vessel_speeds[i]
            hist_delay = historical_delays[i]
            
            # Mathematical probability score mapping
            # Weather: Stormy (+2.5), Foggy (+1.2), Rainy (+0.6)
            # Congestion: High (+1.8), Medium (+0.8)
            # Distance: longer distance increases delay chance
            # Speed: slower speed increases delay risk
            # Historical Delay: directly correlates
            score = (
                (w_val * 0.8) +
                (dist / 3000.0) +
                (c_val * 0.4) +
                (cong_val * 1.0) -
                ((speed - 18) * 0.2) +
                (hist_delay * 0.05) -
                2.8
            )
            
            # Sigmoid probability
            prob = 1.0 / (1.0 + math.exp(-score))
            
            # Add random noise
            prob_with_noise = prob + np.random.uniform(-0.12, 0.12)
            prob_with_noise = max(0.0, min(1.0, prob_with_noise))
            
            # Target variable (Delayed: 1, On-Time: 0)
            delayed = 1 if prob_with_noise > 0.5 else 0
            
            data.append({
                "weather": weathers[i],
                "weather_encoded": w_val,
                "distance": dist,
                "cargo_type": cargo_types[i],
                "cargo_encoded": c_val,
                "port_congestion": congestions[i],
                "congestion_encoded": cong_val,
                "vessel_speed": speed,
                "historical_delay": hist_delay,
                "delayed": delayed
            })
            
        return pd.DataFrame(data)

    def train_models(self):
        logger.info("Generating training dataset for ML model...")
        df = self.generate_synthetic_data()
        
        features = ["weather_encoded", "distance", "cargo_encoded", "congestion_encoded", "vessel_speed", "historical_delay"]
        X = df[features]
        y = df["delayed"]
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # 1. Random Forest
        logger.info("Training Random Forest Classifier...")
        self.rf_model = RandomForestClassifier(n_estimators=100, max_depth=8, random_state=42)
        self.rf_model.fit(X_train, y_train)
        rf_preds = self.rf_model.predict(X_test)
        
        # 2. Decision Tree
        logger.info("Training Decision Tree Classifier...")
        self.dt_model = DecisionTreeClassifier(max_depth=5, random_state=42)
        self.dt_model.fit(X_train, y_train)
        dt_preds = self.dt_model.predict(X_test)
        
        # 3. Logistic Regression
        logger.info("Training Logistic Regression...")
        self.lr_model = LogisticRegression(max_iter=1000, random_state=42)
        self.lr_model.fit(X_train, y_train)
        lr_preds = self.lr_model.predict(X_test)
        
        # Calculate Metrics
        self.metrics = {
            "Random Forest": {
                "accuracy": round(accuracy_score(y_test, rf_preds), 4),
                "precision": round(precision_score(y_test, rf_preds), 4),
                "recall": round(recall_score(y_test, rf_preds), 4),
            },
            "Decision Tree": {
                "accuracy": round(accuracy_score(y_test, dt_preds), 4),
                "precision": round(precision_score(y_test, dt_preds), 4),
                "recall": round(recall_score(y_test, dt_preds), 4),
            },
            "Logistic Regression": {
                "accuracy": round(accuracy_score(y_test, lr_preds), 4),
                "precision": round(precision_score(y_test, lr_preds), 4),
                "recall": round(recall_score(y_test, lr_preds), 4),
            }
        }
        
        self.is_trained = True
        logger.info("All ML models trained successfully. Metrics saved.")
        logger.info(f"Model Metrics: {self.metrics}")

    def predict_delay(self, weather: str, distance: float, cargo_type: str, port_congestion: str, vessel_speed: float, historical_delay: float):
        """Runs inference against all three models and returns probabilities/actions"""
        if not self.is_trained:
            self.train_models()
            
        w_val = WEATHER_MAP.get(weather, 0)
        c_val = CARGO_MAP.get(cargo_type, 0)
        cong_val = CONGESTION_MAP.get(port_congestion, 0)
        
        feature_df = pd.DataFrame(
            [[w_val, distance, c_val, cong_val, vessel_speed, historical_delay]],
            columns=["weather_encoded", "distance", "cargo_encoded", "congestion_encoded", "vessel_speed", "historical_delay"]
        )
        
        # Predict probabilities
        rf_prob = float(self.rf_model.predict_proba(feature_df)[0][1])
        dt_prob = float(self.dt_model.predict_proba(feature_df)[0][1])
        lr_prob = float(self.lr_model.predict_proba(feature_df)[0][1])
        
        predictions = []
        for name, prob in [("Random Forest", rf_prob), ("Decision Tree", dt_prob), ("Logistic Regression", lr_prob)]:
            # Risk Level
            if prob < 0.30:
                risk_level = "Low"
                action = "Proceed as scheduled. Continue monitoring weather feeds and ETA reports."
            elif prob < 0.70:
                risk_level = "Medium"
                action = "Optimize voyage parameters. Recommend speed increase (+1.5 knots) or prepare destination operations for early gate-in."
            else:
                risk_level = "High"
                action = "Alert operations executive. Recommend re-routing vessel, shifting bunkering ports, or requesting delayed delivery clearance. Notify customer."
                
            predictions.append({
                "algorithm": name,
                "delay_probability": round(prob, 4),
                "risk_level": risk_level,
                "suggested_action": action
            })
            
        # Determine the best algorithm based on Accuracy
        best_alg = max(self.metrics.keys(), key=lambda k: self.metrics[k]["accuracy"])
        
        return {
            "predictions": predictions,
            "best_algorithm": best_alg
        }

    def get_metrics(self):
        """Returns comparison metrics for the dashboard"""
        if not self.is_trained:
            self.train_models()
            
        return [
            {
                "algorithm": name,
                "accuracy": data["accuracy"],
                "precision": data["precision"],
                "recall": data["recall"]
            }
            for name, data in self.metrics.items()
        ]

# Global instance of MLService
ml_service = MLService()
