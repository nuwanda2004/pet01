import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from datetime import datetime

# Настройки подключения
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "4093")
DB_NAME = os.getenv("DB_NAME", "training_db")


def create_database():
    """Создает базу данных если она не существует"""
    try:
        # Подключаемся к postgres для создания новой БД
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database="postgres"
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)

        cursor = conn.cursor()

        # Проверяем, существует ли база данных
        cursor.execute(
            "SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s",
            (DB_NAME,)
        )
        exists = cursor.fetchone()

        if not exists:
            cursor.execute(f'CREATE DATABASE "{DB_NAME}"')
            print(f"База данных '{DB_NAME}' создана успешно!")
        else:
            print(f"База данных '{DB_NAME}' уже существует.")

        cursor.close()
        conn.close()

    except psycopg2.Error as e:
        print(f"Ошибка при создании базы данных: {e}")
        raise


def create_tables():
    """Создает таблицы в базе данных"""
    try:
        # Подключаемся к нашей базе данных
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )

        cursor = conn.cursor()

        # Создаем таблицу пользователей
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS users
                       (
                           id
                           SERIAL
                           PRIMARY
                           KEY,
                           name
                           VARCHAR
                       (
                           100
                       ) NOT NULL,
                           email VARCHAR
                       (
                           150
                       ) UNIQUE NOT NULL,
                           age INTEGER CHECK
                       (
                           age >
                           0
                           AND
                           age <
                           150
                       ),
                           created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                           )
                       """)

        # Создаем таблицу тренировок
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS workouts
                       (
                           id
                           SERIAL
                           PRIMARY
                           KEY,
                           user_id
                           INTEGER
                           NOT
                           NULL,
                           title
                           VARCHAR
                       (
                           200
                       ) NOT NULL,
                           description TEXT,
                           duration_minutes INTEGER NOT NULL CHECK
                       (
                           duration_minutes >
                           0
                       ),
                           calories_burned INTEGER CHECK
                       (
                           calories_burned
                           >=
                           0
                       ),
                           created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                           FOREIGN KEY
                       (
                           user_id
                       ) REFERENCES users
                       (
                           id
                       ) ON DELETE CASCADE
                           )
                       """)

        # Создаем индексы для оптимизации запросов
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_workouts_user_id ON workouts(user_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_workouts_created_at ON workouts(created_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")

        conn.commit()
        print("Таблицы созданы успешно!")

        cursor.close()
        conn.close()

    except psycopg2.Error as e:
        print(f"Ошибка при создании таблиц: {e}")
        raise


def insert_sample_data():
    """Добавляет тестовые данные"""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )

        cursor = conn.cursor()

        # Проверяем, есть ли уже данные
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]

        if user_count == 0:
            # Добавляем тестовых пользователей
            sample_users = [
                ("Алексей Петров", "alex@example.com", 25),
                ("Мария Иванова", "maria@example.com", 30),
                ("Дмитрий Сидоров", "dmitry@example.com", 28),
            ]

            cursor.executemany(
                "INSERT INTO users (name, email, age) VALUES (%s, %s, %s)",
                sample_users
            )

            # Получаем ID созданных пользователей
            cursor.execute("SELECT id FROM users ORDER BY id")
            user_ids = [row[0] for row in cursor.fetchall()]

            # Добавляем тестовые тренировки
            sample_workouts = [
                (user_ids[0], "Утренняя пробежка", "Легкий бег в парке", 30, 300),
                (user_ids[0], "Силовая тренировка", "Упражнения с весами", 45, 400),
                (user_ids[1], "Йога", "Растяжка и медитация", 60, 200),
                (user_ids[1], "Плавание", "Бассейн 1000м", 40, 350),
                (user_ids[2], "Велосипед", "Поездка по городу", 90, 600),
                (user_ids[2], "Футбол", "Игра с друзьями", 120, 800),
            ]

            cursor.executemany(
                """
                INSERT INTO workouts (user_id, title, description, duration_minutes, calories_burned)
                VALUES (%s, %s, %s, %s, %s)
                """,
                sample_workouts
            )

            conn.commit()
            print("Тестовые данные добавлены успешно!")
        else:
            print("Тестовые данные уже существуют.")

        cursor.close()
        conn.close()

    except psycopg2.Error as e:
        print(f"Ошибка при добавлении тестовых данных: {e}")
        raise


def check_connection():
    """Проверяет подключение к базе данных"""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )

        cursor = conn.cursor()
        cursor.execute("SELECT version()")
        version = cursor.fetchone()[0]
        print(f"Подключение успешно! Версия PostgreSQL: {version}")

        # Выводим статистику
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM workouts")
        workout_count = cursor.fetchone()[0]

        print(f"В базе данных: {user_count} пользователей, {workout_count} тренировок")

        cursor.close()
        conn.close()

        return True

    except psycopg2.Error as e:
        print(f"Ошибка подключения: {e}")
        return False


def main():
    """Основная функция настройки базы данных"""
    print("🏃 Настройка базы данных для Training API...")
    print(f"Подключение к: {DB_HOST}:{DB_PORT}")

    try:
        # Шаг 1: Создаем базу данных
        print("\n1. Создание базы данных...")
        create_database()

        # Шаг 2: Создаем таблицы
        print("\n2. Создание таблиц...")
        create_tables()

        # Шаг 3: Добавляем тестовые данные
        print("\n3. Добавление тестовых данных...")
        insert_sample_data()

        # Шаг 4: Проверяем подключение
        print("\n4. Проверка подключения...")
        if check_connection():
            print("\n✅ База данных настроена успешно!")
            print("\nДля запуска API используйте команду:")
            print("uvicorn main:app --reload")
            print("\nДокументация API будет доступна по адресу: http://localhost:8000/docs")
        else:
            print("\n❌ Ошибка при проверке подключения!")

    except Exception as e:
        print(f"\n❌ Ошибка при настройке базы данных: {e}")


if __name__ == "__main__":
    main()