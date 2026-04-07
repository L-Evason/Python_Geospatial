To initialise the database container rename .env.example to .env and then run the following docker commands

-- docker compose build ---> builds the containers as instructed within the docker files.
-- docker compose up -d db ---> starts the PostgreSQL database
-- docker compose run --rm setup-data

If the set up phase encounters an error run the following commands
    -- docker compose down -v
    -- docker compose build --no-cache OR docker compose build --no-cache setup-data
    -- docker compose up -d db
    -- docker compose run --rm setup-data

If you get the following error message
    Connecting...
    Exception: 504 Server Error: Gateway Timeout for url: https://overpass-api.de/api/interpreter
    
    Then just run docker compose run --rm setup-data

To test the inserts run the following
    -- docker compose exec db psql -U map_maker -d isochrone -c "SELECT COUNT(*) FROM ways;"

You can open a postgreSQL shell in a terminal or with cmd rooted at the parent directory using 
    -- docker exec -it python_geospatial-db-1 psql -U map_maker -d isochrone
You can run sql commands on the db from this shell if you wish to do so

If you wish to confirm the saved JSON and its file size run
    -- docker run --rm -v osm_cache:/data alpine ls -lh /data/

If the default region has not been changed this should return ~ 
    count
    -------
    271108 - 307070
    (1 row)

Assuming the OSM_REGION of the .env file has not been changed you should get ~ 90500 postcodes

This portion of the database set up can take several minutes. Unfortunately you will just have to be patient.

The port that the containerised database listens on is 5433.
To connect to the database using an external programme the host should be 127.0.0.1 and the port 5433.
This is to avoid conflicts with any local postgres instances that may be running in the background.

The database name, user, and password can be changed by editing the .env file.
You can also change the download target region as well.


To start the app the api layer must be built and then started
If the api layer has not been built run the below
    -- docker compose build --no-cache api

To run the api use the command
    -- docker compose run --rm api


----------------------------------------------------------------------------------------------------
Data Sources

This project uses data from the Office for National Statistics (ONS) Postcode Directory (ONSPD).
Contains OS data © Crown copyright and database right 2026.
Contains National Statistics data © Crown copyright and database right 2026.
Licensed under the Open Government Licence v3.0.

This project also retrieves data from OpenStreetMap.
© OpenStreetMap contributors.
Licensed under the Open Database Licence (ODbL) v1.0.

Users of this project download and build their own databases locally. No ONS or OpenStreetMap
data is redistributed with this repository.
----------------------------------------------------------------------------------------------------