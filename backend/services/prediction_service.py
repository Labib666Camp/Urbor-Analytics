import numpy as np
from datetime import datetime, timedelta

class PredictionService:
    def predict_next_30_days(self, historical_data: list, target_key: str):
        """
        AR(1) Model with Uncertainty Calculation.
        """
        if not historical_data or len(historical_data) < 3:
            return {"data": [], "confidence": 0, "explanation": "Not enough data."}

        # 1. Extract values
        values = [d[target_key] for d in historical_data]
        dates = [d['date'] for d in historical_data]
        
        # 2. Fit AR(1) Parameters
        y = np.array(values[1:])
        x = np.array(values[:-1])
        
        mu = np.mean(values)
        numerator = np.sum((x - mu) * (y - mu))
        denominator = np.sum((x - mu) ** 2)
        
        phi = numerator / denominator if denominator != 0 else 0
        c = mu * (1 - phi)
        
        # 3. Calculate Uncertainty (Standard Deviation of Residuals)
        # How much did real data deviate from the trend?
        residuals = y - (c + phi * (x - mu))
        sigma = np.std(residuals)
        
        # Normalize Confidence (0 to 100%)
        # If variance (sigma) is high relative to mean, confidence is low.
        cv = sigma / (mu + 0.0001) # Coefficient of Variation
        confidence_score = max(0, min(100, 100 * (1 - cv * 2))) # Heuristic scaling
        
        # Generate Text Explanation
        trend = "stable"
        if phi > 0.8: trend = "highly predictable"
        elif phi < 0.3: trend = "volatile"
        
        explanation = (
            f"Forecast has {int(confidence_score)}% confidence. "
            f"The historical trend is {trend} with a variance of +/- {sigma:.3f}."
        )

        # 4. Predict Future
        last_date = datetime.strptime(dates[-1], "%Y-%m-%d")
        predictions = []
        current_val = values[-1]
        
        for i in range(1, 31):
            # Add some randomness based on sigma to simulate uncertainty cone boundaries
            # For the main line, we keep it deterministic
            next_val = c + phi * (current_val - mu)
            current_val = next_val
            next_date = last_date + timedelta(days=i)
            
            predictions.append({
                'date': next_date.strftime("%Y-%m-%d"),
                target_key: max(0, min(1, current_val)) 
            })
            
        return {
            "data": predictions,
            "confidence": int(confidence_score),
            "explanation": explanation
        }

prediction_service = PredictionService()