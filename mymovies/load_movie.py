import os
import environ
import requests
import psycopg2
from  datetime import datetime, date, timezone 
import sys


def add_person_data(person_id, headers, conn):
    """Cargar datos completos de una persona desde TMDB"""
    try:
        # Obtener datos de la persona
        r = requests.get(f'https://api.themoviedb.org/3/person/{person_id}?language=en-US', headers=headers)
        if r.status_code != 200:
            print(f"Error fetching person {person_id}: {r.status_code}")
            return
        
        p = r.json()
        cur = conn.cursor()

        # Obtener redes sociales
        social_media = {}
        r_socials = requests.get(f'https://api.themoviedb.org/3/person/{person_id}/external_ids', headers=headers)
        if r_socials.status_code == 200:
            social_media = r_socials.json()

        # Convertir birth_date
        birth_date = None
        if p.get('birthday'):
            try:
                date_obj = date.fromisoformat(p['birthday'])
                birth_date = datetime.combine(date_obj, datetime.min.time()).astimezone(timezone.utc)
            except:
                pass

        # Convertir death_date
        death_date = None
        if p.get('deathday'):
            try:
                date_obj = date.fromisoformat(p['deathday'])
                death_date = datetime.combine(date_obj, datetime.min.time()).astimezone(timezone.utc)
            except:
                pass

        # Verificar si la persona existe
        sql = 'SELECT id FROM movies_person WHERE tmdb_id = %s'
        cur.execute(sql, (person_id,))
        person_result = cur.fetchone()
        # Si no existe por tmdb_id, buscar por nombre cuando tmdb_id esté vacío
        if not person_result:
            sql = '''
                SELECT id
                FROM movies_person
                WHERE tmdb_id IS NULL
                AND LOWER(name) = LOWER(%s)
                LIMIT 1
            '''
            cur.execute(sql, (p.get('name'),))
            person_result = cur.fetchone()
        person_exists = person_result is not None
        person_db_id = person_result[0] if person_exists else None

        # Procesar also_known_as
        also_known_as = ', '.join(p.get('also_known_as', [])) if p.get('also_known_as') else None

        person_data = (
            p.get('name'), 
            also_known_as,
            p.get('biography', ''), 
            birth_date,
            death_date,
            p.get('place_of_birth', ''),
            p.get('profile_path'),
            p.get('gender'),
            person_id,
            p.get('popularity', 0),
            p.get('known_for_department', ''),
            social_media.get('imdb_id'),
            social_media.get('twitter_id'),
            social_media.get('instagram_id'),
            social_media.get('tiktok_id')
        )

        if person_exists:
            # Actualizar persona existente
            sql = '''UPDATE movies_person SET
                     name = %s,
                     also_known_as = %s,
                     biography = %s,
                     birth_date = %s,
                     death_date = %s,
                     birth_place = %s,
                     profile_path = %s,
                     gender = %s,
                     tmdb_id = %s,
                     popularity = %s,
                     known_for_department = %s,
                     imdb_id = %s,
                     twitter = %s,
                     instagram = %s,
                     tiktok = %s
                     WHERE id = %s'''
            update_data = person_data + (person_db_id,)
            cur.execute(sql, update_data)
            print(f"  └─ Updated person: {p.get('name')}")
        else:
            # Insertar nueva persona
            sql = '''INSERT INTO movies_person 
                     (name,
                      also_known_as,
                      biography,
                      birth_date,
                      death_date,
                      birth_place,
                      profile_path,
                      gender,
                      tmdb_id,
                      popularity,
                      known_for_department,
                      imdb_id,
                      twitter,
                      instagram,
                      tiktok) 
                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)'''
            cur.execute(sql, person_data)
            print(f"  └─ Added person: {p.get('name')}")
        
        conn.commit()
    except Exception as e:
        print(f"Error loading person data for {person_id}: {e}")


def add_movie(movie_id):
    env = environ.Env()
    environ.Env.read_env('.env')
    print('API_KEY: ', env('API_KEY'))
    print('API_TOKEN: ', env('API_TOKEN'))

    '''
    url --request GET \
         --url 'https://api.themoviedb.org/3/movie/76341?language=en-US' \
         --header 'Authorization: Aasdfqwer' \
         --header 'accept: application/json'
    '''
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {env('API_TOKEN')}"}



    r = requests.get(f'https://api.themoviedb.org/3/movie/{movie_id}?language=en-US', headers=headers) 
    print(r.json())
    m = r.json()

    conn = psycopg2.connect(dbname='django', host=r'/tmp')
    cur = conn.cursor()

    sql = 'SELECT id FROM movies_movie WHERE tmdb_id = %s'
    cur.execute(sql, (movie_id,))
    movie_result = cur.fetchone()
    movie_exists = movie_result is not None
    movie_db_id = movie_result[0] if movie_exists else None

    print(movie_result)

    r = requests.get(f'https://api.themoviedb.org/3/movie/{movie_id}/credits?language=en-US', headers=headers) 
    credits = r.json()


    actors = [(actor['id'], actor['name'], actor['known_for_department']) for actor in credits['cast'][:10]]
    crew = [(job['id'], job['name'], job['job']) for job in credits['crew'][:15]]

    credits_list = actors + crew




    jobs = [job for person_id, person, job in credits_list]
    jobs = set(jobs)
    print(jobs)

    sql = 'SELECT * FROM movies_job WHERE name IN %s'
    cur.execute(sql, (tuple(jobs),))
    jobs_in_db = cur.fetchall()

    jobs_to_create = [(name,) for name in  jobs if name not in [name for id, name in jobs_in_db]]
    sql = 'INSERT INTO movies_job (name) values  (%s)'
    cur.executemany(sql, jobs_to_create) 


    person_ids = {person_id for person_id, person, job in credits_list}
    print(person_ids)
    for person_id in person_ids:
        add_person_data(person_id, headers, conn)


    genres = [  d['name']  for  d in m['genres']] 
    print(genres)

    sql = 'SELECT * FROM movies_genre WHERE name IN %s'
    cur.execute(sql, (tuple(genres),))
    genres_in_db = cur.fetchall()

    genres_to_create = [(name,) for name in  genres if name not in [name for id, name in genres_in_db]]
    sql = 'INSERT INTO movies_genre (name) values  (%s)'
    cur.executemany(sql, genres_to_create) 



    date_obj = date.fromisoformat(m['release_date']) 
    date_time = datetime.combine(date_obj, datetime.min.time())

    movie_tuple = (m['title'], m['overview'], date_time.astimezone(timezone.utc), m['runtime'], 
                   m['budget'] , movie_id, m['revenue'], m['poster_path'] )
    print(movie_tuple)

    if movie_exists:
        sql = '''UPDATE movies_movie SET
                 title = %s,
                 overview = %s,
                 release_date = %s,
                 running_time = %s,
                 budget = %s,
                 tmdb_id = %s,
                 revenue = %s,
                 poster_path = %s
                 WHERE id = %s'''
        cur.execute(sql, movie_tuple + (movie_db_id,))

        sql = 'DELETE FROM movies_movie_genres WHERE movie_id = %s'
        cur.execute(sql, (movie_db_id,))

        sql = 'DELETE FROM movies_moviecredit WHERE movie_id = %s'
        cur.execute(sql, (movie_db_id,))
    else:
        sql = '''INSERT INTO movies_movie 
                 (title,
                  overview,
                  release_date,
                  running_time,
                  budget,
                  tmdb_id,
                  revenue,
                  poster_path) values  (%s, %s, %s, %s, %s, %s, %s, %s);'''
        cur.execute(sql, movie_tuple)

        sql = 'SELECT id FROM movies_movie WHERE tmdb_id = %s'
        cur.execute(sql, (movie_id,))
        movie_db_id = cur.fetchone()[0]

     
    sql = '''INSERT INTO movies_movie_genres (movie_id, genre_id)
             SELECT %s as movie_id, id as genre_id 
             FROM movies_genre 
             WHERE name IN %s'''
    cur.execute(sql, (movie_db_id, tuple(genres),))


    print(credits_list)
    for credit in credits_list:
        sql = '''INSERT INTO movies_moviecredit (movie_id, person_id, job_id)
                 SELECT %s,
                 (SELECT id FROM movies_person WHERE tmdb_id = %s)  as person_id,
                 (SELECT id FROM movies_job WHERE name = %s)  as job_id
                 '''
        cur.execute(sql, (movie_db_id, credit[0], credit[2]))

    conn.commit()

if __name__ == "__main__":
    add_movie(int(sys.argv[1]))
