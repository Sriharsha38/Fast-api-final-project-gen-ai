from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI()

# -------------------------------
#  Root
# -------------------------------
@app.get("/")
def home():
    return {"message": "Welcome to CineStar Booking"}


# -------------------------------
# Movies Data
# -------------------------------
movies = [
    {"id": 1, "title":"Avengers", "genre": "Action", "language": "English", "duration_mins": 150, "ticket_price": 250, "seats_available": 50},
    {"id": 2, "title": "RRR","genre": "Action", "language": "Telugu", "duration_mins": 180, "ticket_price":300, "seats_available": 40},
    {"id": 3, "title": "Inception", "genre": "Drama", "language": "English", "duration_mins": 140, "ticket_price": 200, "seats_available": 60},
    {"id": 4, "title": "Joker", "genre": "Drama", "language": "English", "duration_mins": 130, "ticket_price": 180, "seats_available": 25},
    {"id": 5, "title" :"Hangover", "genre": "Comedy", "language": "English", "duration_mins": 110, "ticket_price": 150, "seats_available": 20},
    {"id": 6, "title": "Conjuring", "genre": "Horror", "language": "English", "duration_mins": 120, "ticket_price": 220, "seats_available": 35},
]

bookings = []
booking_counter = 1

holds = []
hold_counter = 1


# -------------------------------
# Helper: Find Movie
# -------------------------------
def find_movie(movie_id: int):
    return next((m for m in movies if m["id"] == movie_id), None)


# -------------------------------
# GET /movies
# -------------------------------
@app.get("/movies")
def get_movies():
    return {
        "movies": movies,
        "total": len(movies),
        "total_seats_available": sum(m["seats_available"] for m in movies)
    }


# -------------------------------
#  Summary (MUST be before /movies/{id})
# -------------------------------
@app.get("/movies/summary")
def movies_summary():
    prices = [m["ticket_price"] for m in movies]

    genre_count = {}
    for m in movies:
        genre_count[m["genre"]] = genre_count.get(m["genre"], 0) + 1

    return {
        "total_movies": len(movies),
        "most_expensive_ticket": max(prices),
        "cheapest_ticket": min(prices),
        "total_seats": sum(m["seats_available"] for m in movies),
        "movies_by_genre": genre_count
    }


# -------------------------------
#  Filter
# -------------------------------
def filter_movies_logic(genre, language, max_price, min_seats):
    result = movies

    if genre is not None:
        result = [m for m in result if m["genre"].lower() == genre.lower()]

    if language is not None:
        result = [m for m in result if m["language"].lower() == language.lower()]

    if max_price is not None:
        result = [m for m in result if m["ticket_price"] <= max_price]

    if min_seats is not None:
        result = [m for m in result if m["seats_available"] >= min_seats]

    return result


@app.get("/movies/filter")
def filter_movies(
    genre: Optional[str] = None,
    language: Optional[str] = None,
    max_price: Optional[int] = None,
    min_seats: Optional[int] = None
):
    result = filter_movies_logic(genre, language, max_price, min_seats)
    return {"movies": result, "count": len(result)}


# -------------------------------
#  Search
# -------------------------------
@app.get("/movies/search")
def search_movies(keyword: str):
    result = [
        m for m in movies
        if keyword.lower() in m["title"].lower()
        or keyword.lower() in m["genre"].lower()
        or keyword.lower() in m["language"].lower()
    ]
    if not result:
        return {"message": "No movies found"}
    return {"movies": result, "total_found": len(result)}


# -------------------------------
# Sort
# -------------------------------
@app.get("/movies/sort")
def sort_movies(sort_by: str = "ticket_price", order: str = "asc"):
    valid = ["ticket_price", "title", "duration_mins", "seats_available"]

    if sort_by not in valid:
        raise HTTPException(status_code=400, detail="Invalid sort field")

    reverse = order == "desc"
    return {"movies": sorted(movies, key=lambda x: x[sort_by], reverse=reverse)}


# -------------------------------
# Pagination
# -------------------------------
@app.get("/movies/page")
def paginate_movies(page: int = 1, limit: int = 3):
    start = (page - 1) * limit
    end = start + limit

    total = len(movies)
    total_pages = (total + limit - 1) // limit

    return {
        "page": page,
        "total_pages": total_pages,
        "movies": movies[start:end]
    }


# -------------------------------
# Browse (ALL combined)
# -------------------------------
@app.get("/movies/browse")
def browse_movies(
    keyword: Optional[str] = None,
    genre: Optional[str] = None,
    language: Optional[str] = None,
    sort_by: str = "ticket_price",
    order: str = "asc",
    page: int = 1,
    limit: int = 3
):
    result = movies

    if keyword:
        result = [m for m in result if keyword.lower() in m["title"].lower()
                  or keyword.lower() in m["genre"].lower()
                  or keyword.lower() in m["language"].lower()]

    if genre:
        result = [m for m in result if m["genre"].lower() == genre.lower()]

    if language:
        result = [m for m in result if m["language"].lower() == language.lower()]

    reverse = order == "desc"
    result = sorted(result, key=lambda x: x[sort_by], reverse=reverse)

    start = (page - 1) * limit
    end = start + limit

    return {"total": len(result), "movies": result[start:end]}


# -------------------------------
#  Get Movie by ID (KEEP LAST!)
# -------------------------------
@app.get("/movies/{movie_id}")
def get_movie(movie_id: int):
    movie = find_movie(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


# -------------------------------
# Booking Model
# -------------------------------
class BookingRequest(BaseModel):
    customer_name: str = Field(..., min_length=2)
    movie_id: int = Field(..., gt=0)
    seats: int = Field(..., gt=0, le=10)
    phone: str = Field(..., min_length=10)
    seat_type: str = "standard"
    promo_code: Optional[str] = ""


# -------------------------------
#  Cost Calculation
# -------------------------------
def calculate_ticket_cost(base_price, seats, seat_type, promo_code=""):
    multiplier = 1

    if seat_type == "premium":
        multiplier = 1.5
    elif seat_type == "recliner":
        multiplier = 2

    original = base_price * seats * multiplier

    discount = 0
    if promo_code == "SAVE10":
        discount = 0.1
    elif promo_code == "SAVE20":
        discount = 0.2

    final = original * (1 - discount)

    return original, final


# -------------------------------
#  Bookings
# -------------------------------
@app.get("/bookings")
def get_bookings():
    return {
        "bookings": bookings,
        "total": len(bookings),
        "total_revenue": sum(b["total_cost"] for b in bookings)
    }


@app.post("/bookings")
def create_booking(request: BookingRequest):
    global booking_counter

    movie = find_movie(request.movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    if movie["seats_available"] < request.seats:
        raise HTTPException(status_code=400, detail="Not enough seats")

    original, final = calculate_ticket_cost(
        movie["ticket_price"],
        request.seats,
        request.seat_type,
        request.promo_code
    )

    movie["seats_available"] -= request.seats

    booking = {
        "booking_id": booking_counter,
        "customer_name": request.customer_name,
        "movie_title": movie["title"],
        "seats": request.seats,
        "seat_type": request.seat_type,
        "original_cost": original,
        "total_cost": final
    }

    bookings.append(booking)
    booking_counter += 1

    return booking


# -------------------------------
#  Add Movie
# -------------------------------
class NewMovie(BaseModel):
    title: str = Field(..., min_length=2)
    genre: str = Field(..., min_length=2)
    language: str = Field(..., min_length=2)
    duration_mins: int = Field(..., gt=0)
    ticket_price: int = Field(..., gt=0)
    seats_available: int = Field(..., gt=0)


@app.post("/movies", status_code=status.HTTP_201_CREATED)
def add_movie(movie: NewMovie):
    for m in movies:
        if m["title"].lower() == movie.title.lower():
            raise HTTPException(status_code=400, detail="Duplicate movie")

    new_movie = movie.dict()
    new_movie["id"] = len(movies) + 1

    movies.append(new_movie)
    return new_movie



from typing import Optional
from fastapi import HTTPException

@app.put("/movies/{movie_id}")
def update_movie(
    movie_id: int,
    ticket_price: Optional[int] = None,
    seats_available: Optional[int] = None
):
    movie = find_movie(movie_id)

    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    if ticket_price is not None:
        movie["ticket_price"] = ticket_price

    if seats_available is not None:
        movie["seats_available"] = seats_available

    return {
        "message": "Movie updated successfully",
        "movie": movie
    }
# -------------------------------
# Delete Movie
# -------------------------------
@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int):
    movie = find_movie(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    for b in bookings:
        if b["movie_title"] == movie["title"]:
            raise HTTPException(status_code=400, detail="Movie has bookings")

    movies.remove(movie)
    return {"message": "Deleted"}


# -------------------------------
#  Seat Hold
# -------------------------------
class HoldRequest(BaseModel):
    customer_name: str
    movie_id: int
    seats: int


@app.post("/seat-hold")
def create_hold(request: HoldRequest):
    global hold_counter

    movie = find_movie(request.movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    if movie["seats_available"] < request.seats:
        raise HTTPException(status_code=400, detail="Not enough seats")

    movie["seats_available"] -= request.seats

    hold = {
        "hold_id": hold_counter,
        "customer_name": request.customer_name,
        "movie_id": request.movie_id,
        "seats": request.seats
    }

    holds.append(hold)
    hold_counter += 1

    return hold


@app.get("/seat-hold")
def get_holds():
    return {"holds": holds}


# -------------------------------
# Confirm & Release
# -------------------------------
@app.post("/seat-confirm/{hold_id}")
def confirm_hold(hold_id: int):
    global booking_counter

    hold = next((h for h in holds if h["hold_id"] == hold_id), None)
    if not hold:
        raise HTTPException(status_code=404, detail="Hold not found")

    movie = find_movie(hold["movie_id"])

    booking = {
        "booking_id": booking_counter,
        "customer_name": hold["customer_name"],
        "movie_title": movie["title"],
        "seats": hold["seats"],
        "seat_type": "standard",
        "total_cost": movie["ticket_price"] * hold["seats"]
    }

    bookings.append(booking)
    booking_counter += 1
    holds.remove(hold)

    return booking


@app.delete("/seat-release/{hold_id}")
def release_hold(hold_id: int):
    hold = next((h for h in holds if h["hold_id"] == hold_id), None)
    if not hold:
        raise HTTPException(status_code=404, detail="Hold not found")

    movie = find_movie(hold["movie_id"])
    movie["seats_available"] += hold["seats"]

    holds.remove(hold)

    return {"message": "Released"}


# -------------------------------
# Booking Search/Sort/Page
# -------------------------------
@app.get("/bookings/search")
def search_bookings(customer_name: str):
    return {"bookings": [b for b in bookings if customer_name.lower() in b["customer_name"].lower()]}


@app.get("/bookings/sort")
def sort_bookings(sort_by: str = "total_cost"):
    return {"bookings": sorted(bookings, key=lambda x: x[sort_by])}


@app.get("/bookings/page")
def paginate_bookings(page: int = 1, limit: int = 3):
    start = (page - 1) * limit
    end = start + limit
    return {"bookings": bookings[start:end]}