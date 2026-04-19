import os
import environ
import requests
import psycopg2
from datetime import datetime, date, timezone 
import sys


def add_person(person_id):
    env = environ.Env()
    environ.Env.read_env('.env')
    print('API_KEY: ', env('API_KEY'))
    print('API_TOKEN: ', env('API_TOKEN'))

    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {env('API_TOKEN')}"}

    # Obtener datos de la persona desde TMDB
    r = requests.get(f'https://api.themoviedb.org/3/person/{person_id}?language=en-US', headers=headers) 
    print(r.json())
    p = r.json()

    # Obtener redes sociales
    social_media = {}
    r_socials = requests.get(f'https://api.themoviedb.org/3/person/{person_id}/external_ids', headers=headers)
    if r_socials.status_code == 200:
        socials = r_socials.json()
        social_media = socials

    conn = psycopg2.connect(dbname='django', host='/tmp')
    cur = conn.cursor()

    # Verificar si la persona ya existe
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

    # Convertir birth_date si existe
    birth_date = None
    if p.get('birthday'):
        try:
            date_obj = date.fromisoformat(p['birthday'])
            birth_date = datetime.combine(date_obj, datetime.min.time()).astimezone(timezone.utc)
        except:
            pass

    # Convertir death_date si existe
    death_date = None
    if p.get('deathday'):
        try:
            date_obj = date.fromisoformat(p['deathday'])
            death_date = datetime.combine(date_obj, datetime.min.time()).astimezone(timezone.utc)
        except:
            pass

    # Procesar also_known_as (es una lista)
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
        conn.commit()
        print(f"Person {p['name']} updated successfully")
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
        conn.commit()
        print(f"Person {p['name']} added successfully")


if __name__ == "__main__":
    add_person(int(sys.argv[1]))

