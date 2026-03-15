This guide assumes that: 
- Docker is installed (https://docs.docker.com/get-docker/)
- Docker Composer is installed (https://docs.docker.com/compose/install/)
- Your versions (Docker 27.0.3 and Compose v2.28.1) are fully compatible
- Postman installed (or other API Testing Tool)

1. Prerequisites
   - Ensure the following tools are installed on your system.
   1. ```docker --version``` - Docker version 27.0.3 (depending on your installation)
   2. ```docker compose version``` - Docker Compose version v2.28.1 (depending on your installation)
2. Clone the Repository
   - Clone the project from Git:
   1. ```git clone https://github.com/tszchung019/my_app.git```
   2. ```cd my_app```
3. Environment Variables
   - Create a ```.env``` file in the project directory for the environment variables listed in ```.env.example```. Make sure they are at the same level. Copy ```.env.example``` to your ```.env``` file created.
   - In the ```.env``` file, set ```DJANGO_SUPERUSER_USERNAME```, ```DJANGO_SUPERUSER_EMAIL``` and ```DJANGO_SUPERUSER_PASSWORD``` to your desired credentials. If they are not set, they will fall back to 'admin', 'admin@example.com' and 'admin' respectively as shown in the ```entrypoint.sh``` file.
4. Build and start the Docker Containers 
   - Build the containers defined in ```docker-compose.yaml```:
   1. ```docker compose up --build```
   - This will:
   1. Build the ```django-app```, ```redis```, ```celery-worker``` and ```celery-beat``` containers
   2. Install Python dependencies in ```requirements.txt```
   3. Prepare the runtime environment 
      1. runs ```entrypoint.sh``` that executes ```migrations```, ```createsuperuser```, ```collectstatic```
   4. Start the application
5. Access the Application
   - Once the containers are running, open:
   1. ```http://localhost:8000/admin```
   2. Login with credentials, the default credentials is set to 'admin' for username and 'admin' for password.
   3. You should see the ```Customer``` and ```Order``` models and the Celery tasks.
   4. At this point the data is not loaded yet, the ```Customer``` and ```Order``` models should be empty.
6. Load Testing Data
   - In another terminal, execute the command: 
   1. ```docker compose run --rm django-app python manage.py seed_test_data```
   - This will load the testing data in ```/customers/fixtures/```
     1. The dataset includes 20 valid customers, 8 invalid customers, 50 valid orders and 6 invalid orders.
7. Set Periodic Tasks
   - In Django Admin home ```http://localhost:8000/admin/```, navigate to "PERIODIC TASKS > Periodic tasks"
   - Select "Daily export — active customers and orders":
     1. Under Schedules, modify the "Start Datetime" field. The task start time is set by default to next midnight, as we are going to test the job, set it to 'Today', 'Now'.
     2. You may set EITHER 'Interval Schedule' OR 'Crontab Schedule' - Crontab Schedule is set to "00:00" by default, change to the desired schedule time by clicking on the pencil icon.
     3. If testing 'Interval Schedule', make sure 'Crontab Schedule' is set to '---------'. Click "+" icon to add the desires interval.
     4. While waiting for the job to take effect, you may test the API endpoints in the following section.
8. Test API Endpoints
   - In ```/customers/urls.py```, there are two API endpoints: ```api/get_customer``` and ```api/get_order```. 
   - Open Postman (or other API Testing Tool), send a 'GET' request via ```http://localhost:8000/customers/<uuid:customer_id>``` and ```http://localhost:8000/orders/<uuid:oeder_id>```
   - For customer API, the customer detail and their orders will be shown
   - For order API the order detail will be shown
9. Test Scheduled Job
   - Once the scheduled job is executed, the result ```.csv``` file should be exported to ```/my_app/media/exports/active_customers_orders_yyyymmdd_hhMMss```


Discussions:

Why choose Django -- Django is often considered a strong choice for building a simple CMS (Content Management System) because its architecture and built-in tools eliminate much of the boilerplate normally required in web development. It also comes with a SQLite database by default, making it easy to set up and develop. It also comes with an autometic admin panel, which eliminates the need to build an entire backend dashboard. Django’s Object Relational Mapper (ORM) helps to model Content Management System (CMS) entities easily.

Why SQLite -- it is the default database for Django, it has zero configuration. In addition, it is stored in a single file which makes it perfect for development.

Why Docker and Docker Compose -- it solves the classic "it works on my machine" issue frequently happened in development. With Docker, applications and all its dependencies are packaged into a container, allowing it to run consistently across different environments (development, testing, production). Also, you can create different images for different projects so that they won't conflict with each other. In Dockerfile, it simply includes all the setup process to set up the environment, saving a lot of communication within development team. Docker Compose is useful because it lets you define and run multiple related containers as a single application stack using one configuration file (docker-compose.yml). While Docker runs one container at a time, most real applications require several services working together. (In this project, it has 4 containers) It also make it easy to startup and shutdown the containers.

Application flow:

The seed data is stored in ```/customer/fixture``` folder, in JSON format. In ```seed_test_data.py```, JSON fixtures are loaded → records are validated and foreign keys resolved → valid records are optionally inserted into the database → invalid records are tested to confirm that validation rules correctly reject them.

API -- When a client sends a ```GET``` request to ```/api/customers/<customerId>/```, Django's URL router in ```my_app/urls.py``` strips the ```api/``` prefix and forwards it to ```customers/urls.py```, which validates the UUID format and extracts ```customer_id``` before passing it to the ```get_customer``` view.
The view queries the database using ```Customers.objects.prefetch_related('customerorder').get(id=customer_id)```. The ```prefetch_related``` fetches the customer and all their orders in two queries rather than one per order, avoiding an N+1 problem. If the UUID doesn't match any record, a ```404``` is returned immediately.
The matched customer object is passed to ```CustomerSerializer```, which serialises the customer's fields directly and delegates the nested ```customerorder``` list to ```OrderSerializer```. For each order, ```OrderSerializer``` serialises the field values directly and computes ```order_total``` as ```unit_price × quantity``` via a ```SerializerMethodField``` since it is a derived value not stored in the database.
Django REST Framework's ```Response``` object then converts the serialised Python dictionary to JSON, sets the ```Content-Type``` header to ```application/json```, and returns it to the client with a ```200 OK``` status.

Export -- The task is triggered either by Celery Beat on its scheduled time or manually via ```export_active_customers_orders.delay()```. The Celery worker picks it up from the Redis queue and begins execution. The task opens two database queries. The first fetches all ```Customers``` records with ```status="Active"``` ordered by surname and firstname. If none exist the task exits early and returns a skipped status. The second fetches all ```Orders``` whose related customer is active, using ```select_related("customer")``` to join the customer table in the same query and avoid an N+1 problem. Both querysets are ordered consistently so the CSV rows always appear in the same predictable order. The task then prepares the output directory at ```MEDIA_ROOT/exports/```, creating it if it doesn't exist, and generates a timestamped filename to ensure each run produces a new file rather than overwriting the previous one. Writing to the CSV happens in two passes. The first pass iterates over the orders queryset, writing one row per order with the customer's concatenated name, order details, and a computed ```order_total``` derived from ```unit_price × quantity```. Each customer UUID is recorded in a ```customers_with_orders``` set as orders are written. The second pass iterates over the active customers queryset and writes a placeholder row for any customer whose UUID was not seen in the first pass, ensuring customers with no orders still appear in the export rather than being silently omitted. After writing, the task scans the exports directory and deletes any file whose modification time is older than 30 days, keeping the directory from growing indefinitely. Finally the task returns a summary dictionary containing the filepath, counts of customers and orders exported, total rows written, and a completion timestamp. This summary is stored in Redis as the task result and can be retrieved by the caller via ```result.get()```. If any exception is raised at any point, the task catches it, logs the full traceback, and re-queues itself for up to 3 retries with a 60 second delay between each attempt.

Reflection:

The application is not production ready and may need a few more testing. The database should be moved to PostgresSQL and API error handling can also be improved. For data security, CORS policy is not set strictly and allow_host is also loose.