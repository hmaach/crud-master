from flask import Blueprint, jsonify, request

from .models import Movie, db

movies = Blueprint("movies", __name__, url_prefix="/api/movies")


def read_movie_body():
    """Return the JSON body, or None if it is not a JSON object."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


@movies.get("")
def list_movies():
    query = Movie.query
    title = request.args.get("title")
    if title:
        query = query.filter(Movie.title.ilike(f"%{title}%"))
    return jsonify([movie.to_dict() for movie in query.order_by(Movie.id)])


@movies.post("")
def create_movie():
    data = read_movie_body()
    if not data or not data.get("title"):
        return jsonify({"message": "A JSON body with a 'title' is required"}), 400

    movie = Movie(title=data["title"], description=data.get("description"))
    db.session.add(movie)
    db.session.commit()
    return jsonify(movie.to_dict()), 201


@movies.delete("")
def delete_all_movies():
    count = Movie.query.delete()
    db.session.commit()
    return jsonify({"message": f"{count} movie(s) deleted"})


@movies.get("/<int:movie_id>")
def get_movie(movie_id):
    movie = db.get_or_404(Movie, movie_id)
    return jsonify(movie.to_dict())


@movies.put("/<int:movie_id>")
def update_movie(movie_id):
    movie = db.get_or_404(Movie, movie_id)
    data = read_movie_body()
    if data is None:
        return jsonify({"message": "A JSON body is required"}), 400

    movie.title = data.get("title") or movie.title
    movie.description = data.get("description", movie.description)
    db.session.commit()
    return jsonify(movie.to_dict())


@movies.delete("/<int:movie_id>")
def delete_movie(movie_id):
    movie = db.get_or_404(Movie, movie_id)
    db.session.delete(movie)
    db.session.commit()
    return jsonify({"message": f"Movie {movie_id} deleted"})
