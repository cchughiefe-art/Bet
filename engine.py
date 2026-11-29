import os
import time
import logging
import requests
import pandas as pd
import joblib

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Configuration via environment variables
API_KEY = os.getenv("ODDS_API_KEY", "YOUR_API_KEY_HERE")
SPORT = os.getenv("SPORT_KEY", "basketball_nba")
MODEL_PATH = os.getenv("MODEL_PATH", "predictor_model.pkl")
FETCH_INTERVAL = int(os.getenv("FETCH_INTERVAL", 3600))

def fetch_live_odds():
    """Fetch live odds from The Odds API."""
    url = f"https://api.the-odds-api.com/v4/sports/{SPORT}/odds/"
    params = {
        "apiKey": API_KEY,
        "regions": "us",
        "markets": "spreads",
        "dateFormat": "iso"
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logging.error(f"Error fetching odds: {e}")
        return None

def load_model(path):
    """Load the trained prediction model."""
    if os.path.exists(path):
        return joblib.load(path)
    else:
        logging.warning(f"Model file not found at {path}. Dummy values will be used.")
        return None

def extract_features(game):
    """
    Extract required features for the model from game data.
    Modify this function based on your trained model's feature set.
    """
    # Example placeholder feature array matching model input shape
    return [[0.5, 0.5, 0.0, 0.0]]

def evaluate_games(odds_data, model):
    """Compare model predictions against bookmaker odds."""
    if not odds_data:
        return

    for game in odds_data:
        home_team = game.get("home_team")
        away_team = game.get("away_team")
        bookmakers = game.get("bookmakers", [])

        if not bookmakers:
            continue

        # Extract market spread from the first available bookmaker
        market = bookmakers[0].get("markets", [])[0]
        outcomes = market.get("outcomes", [])
        
        if not outcomes:
            continue

        bookie_spread = outcomes[0].get("point", 0)

        # Generate model prediction if model is loaded
        if model:
            features = extract_features(game)
            predicted_spread = model.predict(features)[0]
        else:
            predicted_spread = 0.0

        edge = abs(predicted_spread - bookie_spread)

        logging.info(f"Match: {home_team} vs {away_team}")
        logging.info(f"Bookmaker Spread: {bookie_spread} | Model Prediction: {predicted_spread}")

        # Flag threshold for value bet
        if edge >= 2.5:
            logging.info(f"[VALUE FOUND] Significant delta ({edge:.2f}) identified for {home_team} vs {away_team}")

def main():
    logging.info("Starting Sports Betting Prediction Engine...")
    model = load_model(MODEL_PATH)
    
    while True:
        odds_data = fetch_live_odds()
        if odds_data:
            evaluate_games(odds_data, model)
        else:
            logging.warning("No data retrieved.")
            
        logging.info(f"Sleeping for {FETCH_INTERVAL} seconds...")
        time.sleep(FETCH_INTERVAL)

if __name__ == "__main__":
    main()
