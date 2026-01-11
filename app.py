import streamlit as st
import pickle
import requests
import logging
import time

# --- 1. Logger Setup ---
# This configures the logs to appear in your terminal
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# Function to fetch posters dynamically using the TMDB API
def fetch_poster(movie_id):
    url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key=8265bd1679663a7ea12ac168da84d2e8&language=en-US"
    
    try:
        logger.info(f"Attempting to fetch poster for Movie ID: {movie_id}")
        
        # Added a timeout so it doesn't hang forever if the internet is slow
        response = requests.get(url, timeout=5) 
        
        # Check if the request was actually successful (status code 200)
        if response.status_code != 200:
            logger.error(f"API Error for ID {movie_id}: Status {response.status_code}")
            return "https://via.placeholder.com/500x750?text=API+Error"
            
        data = response.json()
        poster_path = data.get('poster_path')
        
        if poster_path:
            full_path = "https://image.tmdb.org/t/p/w500/" + poster_path
            logger.info(f"Success: Poster found for ID {movie_id}")
            return full_path
        else:
            logger.warning(f"Warning: No poster path in JSON for ID {movie_id}")
            return "https://via.placeholder.com/500x750?text=No+Poster+Data"

    except requests.exceptions.Timeout:
        logger.error(f"Timeout: Server took too long to respond for ID {movie_id}")
        return "https://via.placeholder.com/500x750?text=Timeout"
    except Exception as e:
        logger.error(f"Critical Error fetching ID {movie_id}: {e}")
        return "https://via.placeholder.com/500x750?text=Error"

def recommend(movie):
    logger.info(f"--- Starting recommendation process for: {movie} ---")
    
    try:
        movie_index = movies_df[movies_df['title'] == movie].index[0]
        logger.info(f"Movie found at index: {movie_index}")
        
        distances = similarity[movie_index]
        movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]
        
        recommended_movies = []
        recommended_posters = []
        
        # Using a status container in UI to show progress
        status_text = st.empty()
        
        for idx, i in enumerate(movies_list):
            movie_id = movies_df.iloc[i[0]].movie_id
            movie_title = movies_df.iloc[i[0]].title
            
            # UI Feedback
            status_text.text(f"Fetching data for: {movie_title} ({idx+1}/5)...")
            
            logger.info(f"Processing recommendation {idx+1}/5: {movie_title}")
            
            recommended_movies.append(movie_title)
            recommended_posters.append(fetch_poster(movie_id))
            
        status_text.empty() # Clear the status text when done
        logger.info("Recommendation process completed successfully.")
        return recommended_movies, recommended_posters
        
    except Exception as e:
        logger.error(f"Error inside recommend logic: {e}")
        st.error(f"An error occurred: {e}")
        return [], []

# --- App Setup ---
st.set_page_config(page_title="Movie Recommender", layout="wide")
st.title("Movie Recommender System")

# Loading the files with error handling
try:
    logger.info("Loading pickle files...")
    movies_df = pickle.load(open('./movies.pkl', 'rb'))
    similarity = pickle.load(open('./similarity.pkl', 'rb'))
    movie_titles = movies_df['title'].values
    logger.info("Files loaded successfully.")

    selected_movie_name = st.selectbox('Please select a movie', movie_titles)

    if st.button('Recommend'):
        with st.spinner('Asking the AI for recommendations...'):
            names, posters = recommend(selected_movie_name)
            
            if names:
                # Displaying in 5 clean columns
                cols = st.columns(5)
                for idx, col in enumerate(cols):
                    with col:
                        st.text(names[idx])
                        st.image(posters[idx])

except FileNotFoundError:
    logger.critical("Pickle files not found.")
    st.error("Missing Files: You must run 'main.ipynb' first to generate 'movies.pkl' and 'similarity.pkl'.")
except Exception as e:
    logger.critical(f"Unexpected crash: {e}")
    st.error("Something went wrong loading the app.")