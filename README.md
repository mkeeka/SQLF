# Team Code Monkeys Major Group Project

## Team Members
The members of the team are:
- Muhammad (Mushtaq) Ahmad
- Mohammed Shafayat Hossain
- Rishi Hundia
- Muhammed Keeka
- James (Efe) Kok
- Maiwand Nikmal

## Project structure
The project is called `poll_monkey`.  It currently consists of a single app `polls`.

## Deployed version of the application
The deployed version of the application can be found at [pollmonkey.live](https://pollmonkey.live).

## Installation instructions
To install the software and use it in your local development environment, you must first set up and activate a local development environment.  From the root of the project:

```
$ virtualenv venv
$ source venv/bin/activate
```

Install all required packages:

```
$ pip3 install -r requirements.txt
```

Migrate the database:

```
$ python3 manage.py migrate
```

Seed the development database with:

```
$ python3 manage.py seed
```

Run all tests with:
```
$ python3 manage.py test
```

## Sources
The packages used by this application are specified in `requirements.txt`

## Basic login:
Teacher ->  Username: janedoe
            Password: Password123@

Student ->  Username: johndoe
            Password: Password123@

Students can still join quizzes without logging in.
