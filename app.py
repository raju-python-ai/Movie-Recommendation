from flask import Flask, request, jsonify, render_template, url_for
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from difflib import get_close_matches
import os
import requests
import zipfile
import io

app = Flask(__name__)

MOVIES_CSV = "movies.csv"  
TOP_N = 6  # Number of recommendations

if not os.path.exists(MOVIES_CSV):
    print(f"{MOVIES_CSV} not found. Downloading from MovieLens...")
    url = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
    r = requests.get(url)
    if r.status_code == 200:
        z = zipfile.ZipFile(io.BytesIO(r.content))
        with z.open("ml-latest-small/movies.csv") as f:
            with open(MOVIES_CSV, "wb") as out:
                out.write(f.read())
        print(f"Downloaded and saved {MOVIES_CSV}")
    else:
        raise RuntimeError("Failed to download MovieLens dataset.")

movies = pd.read_csv(MOVIES_CSV) 
movies['genres'] = movies['genres'].fillna('')  

movies['title_lower'] = movies['title'].str.lower()

cv = CountVectorizer(tokenizer=lambda x: x.split('|'))
genre_matrix = cv.fit_transform(movies['genres'])

cosine_sim = cosine_similarity(genre_matrix, genre_matrix)

title_to_index = pd.Series(movies.index, index=movies['title_lower'])

def find_best_title(query):
    """Return best match title."""
    q = query.strip().lower()
    if q in title_to_index:
        return movies.loc[title_to_index[q], 'title']
    candidates = get_close_matches(q, movies['title_lower'].tolist(), n=1, cutoff=0.6)
    if candidates:
        found = candidates[0]
        return movies.loc[title_to_index[found], 'title']
    return None

def recommend(movie_title, top_n=5):
    """Return top_n recommendations excluding itself."""
    if movie_title is None:
        return []
    idx_list = movies[movies['title'].str.lower() == movie_title.lower()].index
    if len(idx_list) == 0:
        return []
    idx = idx_list[0]
    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    recommended = []
    for i, score in sim_scores[1: top_n+1]:
        recommended.append({
            "title": movies.iloc[i]['title'],
            "genres": movies.iloc[i]['genres']
        })
    return recommended

# ---- Routes ----
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/recommend", methods=["GET"])
def recommend_api():
    query = request.args.get("movie", "")
    if not query:
        return jsonify({"error": "no movie provided", "recommendations": []}), 400

    best_title = find_best_title(query)
    if best_title is None:
        return jsonify({
            "error": "movie not found",
            "message": "No close match found. Try exact title or a different spelling.",
            "recommendations": []
        }), 404

    recs = recommend(best_title, top_n=TOP_N-1)
    return jsonify({
        "query": query,
        "matched_title": best_title,
        "recommendations": recs
    })

if __name__ == "__main__":
    app.run(debug=True)
