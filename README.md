# Southampton Queer Liberation Front

## Project structure
The project is called `SQLF`.  It currently consists of a single app `core`.

## Deployed version of the application
The deployed version of the application can be viewed at [sqlf.uk](https://sqlf.uk). A new deployment is done on every push to the `main` branch.

## Installation instructions
To install the software and use it in your local development environment, you must first set up and activate a local development environment.  From the root of the project:

```
$ python -m venv venv
$ .\venv\Scripts\Activate.ps1
```

Install all required packages:

```
$ pip3 install -r requirements.txt
```

Create a `.env` file next to `manage.py` with these local settings:

```dotenv
ENVIRONMENT=development
SECRET_KEY=replace-with-a-generated-key
ALLOWED_HOSTS=localhost,127.0.0.1
```

Generate a key with `python -c "import secrets; print(secrets.token_hex(32))"`

Create the local SQLite database and FPL cache table:

```
python manage.py migrate
python manage.py createcachetable
```

Run locally with

```
$ python manage.py runserver
```

## Sources
The packages used by this application are specified in `requirements.txt`