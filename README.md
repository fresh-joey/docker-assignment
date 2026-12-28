# Love Calculator

A small Flask web app that gives two names a just-for-fun compatibility score. It stores calculations in PostgreSQL, so the history persists when containers are recreated.

## Project structure

```text
docker-assignment/
├── app.py
├── requirements.txt
├── Dockerfile
├── compose.yaml
├── README.md
└── screenshots/
    ├── application.png
    ├── docker-compose.png
    ├── docker-images.png
    ├── docker-network.png
    ├── docker-volume.png
    └── dockerhub-repository.png
```

## Build and run

Requirements: Docker Engine and the Docker Compose plugin.

Start the application and database:

```bash
docker compose up --build -d
```

Open [http://localhost:5000](http://localhost:5000) in a browser. Check the running services and their images with:

```bash
docker compose ps
docker compose images
```

Stop the containers while preserving database data:

```bash
docker compose down
```

To also remove the stored database data, run `docker compose down -v`.

## Persistence and networking

Compose creates the named volume `postgres_data` and mounts it at `/var/lib/postgresql/data` in the PostgreSQL container. PostgreSQL stores its database files in this volume. Docker manages the volume separately from the project files, and it remains after `docker compose down` unless `-v` is used.

Compose creates a private project network and connects the `app` and `db` services to it. The Flask app reaches PostgreSQL using the hostname `db`, which Compose resolves to the database container. The app publishes port 5000 to the host; PostgreSQL is only available inside the Compose network.

## Services

- `app`: builds the Flask application image from the Dockerfile and serves the web app on port 5000.
- `db`: runs PostgreSQL 17 and stores its data in the `postgres_data` volume.

## Docker Hub

The public image repository is [freshjoey/love-calculator](https://hub.docker.com/r/freshjoey/love-calculator).

Push the app image with:

```bash
docker compose push app
```

## Screenshots

Screenshots in `screenshots/` show the application, Compose services, images, network, volume, and Docker Hub repository.
