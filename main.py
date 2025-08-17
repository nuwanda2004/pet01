from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime

# Настройки подключения к базе данных
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/training_db")

app = FastAPI(
    title="Training API",
    description="API для управления тренировками",
    version="1.0.0"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic модели
class UserBase(BaseModel):
    name: str
    email: str
    age: Optional[int] = None


class UserCreate(UserBase):
    pass


class User(UserBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class WorkoutBase(BaseModel):
    title: str
    description: Optional[str] = None
    duration_minutes: int
    calories_burned: Optional[int] = None


class WorkoutCreate(WorkoutBase):
    user_id: int


class Workout(WorkoutBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        orm_mode = True


# Функция для подключения к БД
def get_db_connection():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    except psycopg2.Error as e:
        raise HTTPException(status_code=500, detail=f"Ошибка подключения к базе данных: {str(e)}")


# Эндпоинты для пользователей
@app.post("/users/", response_model=User)
async def create_user(user: UserCreate):
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                INSERT INTO users (name, email, age)
                VALUES (%s, %s, %s) RETURNING id, name, email, age, created_at
                """,
                (user.name, user.email, user.age)
            )
            result = cursor.fetchone()
            conn.commit()
            return dict(result)
    except psycopg2.IntegrityError:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/users/", response_model=List[User])
async def get_users():
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT id, name, email, age, created_at FROM users ORDER BY created_at DESC")
            results = cursor.fetchall()
            return [dict(row) for row in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/users/{user_id}", response_model=User)
async def get_user(user_id: int):
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT id, name, email, age, created_at FROM users WHERE id = %s", (user_id,))
            result = cursor.fetchone()
            if not result:
                raise HTTPException(status_code=404, detail="Пользователь не найден")
            return dict(result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


# Эндпоинты для тренировок
@app.post("/workouts/", response_model=Workout)
async def create_workout(workout: WorkoutCreate):
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            # Проверяем, существует ли пользователь
            cursor.execute("SELECT id FROM users WHERE id = %s", (workout.user_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail="Пользователь не найден")

            cursor.execute(
                """
                INSERT INTO workouts (user_id, title, description, duration_minutes, calories_burned)
                VALUES (%s, %s, %s, %s,
                        %s) RETURNING id, user_id, title, description, duration_minutes, calories_burned, created_at
                """,
                (workout.user_id, workout.title, workout.description,
                 workout.duration_minutes, workout.calories_burned)
            )
            result = cursor.fetchone()
            conn.commit()
            return dict(result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/workouts/", response_model=List[Workout])
async def get_workouts():
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT id, user_id, title, description, duration_minutes, calories_burned, created_at
                FROM workouts
                ORDER BY created_at DESC
                """
            )
            results = cursor.fetchall()
            return [dict(row) for row in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/users/{user_id}/workouts/", response_model=List[Workout])
async def get_user_workouts(user_id: int):
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT id, user_id, title, description, duration_minutes, calories_burned, created_at
                FROM workouts
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,)
            )
            results = cursor.fetchall()
            return [dict(row) for row in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


# Статистика
@app.get("/users/{user_id}/stats/")
async def get_user_stats(user_id: int):
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT COUNT(*)              as total_workouts,
                       SUM(duration_minutes) as total_minutes,
                       AVG(duration_minutes) as avg_duration,
                       SUM(calories_burned)  as total_calories,
                       AVG(calories_burned)  as avg_calories
                FROM workouts
                WHERE user_id = %s
                """,
                (user_id,)
            )
            result = cursor.fetchone()
            return dict(result) if result else {}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/")
async def root():
    return {
        "message": "Training API работает!",
        "docs": "/docs",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)