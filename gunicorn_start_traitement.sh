#!/bin/bash

NAME="ametcom"                              #Name of the application (*)
DJANGODIR=/var/www/ametcom2_backend             	# Django project directory (*)
SOCKFILE=/var/www/ametcom2_backend/run/gunicorn_traitement.sock        # we will communicate using this unix socket (*)
USER=root                                        # the user to run as (*)
GROUP=webdata                                     # the group to run as (*)
NUM_WORKERS=1                                     # how many worker processes should Gunicorn spawn (*)
TIMEOUT=500
DJANGO_SETTINGS_MODULE=ametcom2_backend.settings_traitement             # which settings file should Django use (*)
DJANGO_WSGI_MODULE=ametcom2_backend.wsgi                     # WSGI module name (*)


/bin/ulimit -n 124000

echo "Starting $NAME as `whoami`"

cd $DJANGODIR
source /root/anaconda3/bin/activate ametcom_env
export DJANGO_SETTINGS_MODULE=$DJANGO_SETTINGS_MODULE
export PYTHONPATH=$DJANGODIR:$PYTHONPATH

# Create the run directory if it doesn't exist
RUNDIR=$(dirname $SOCKFILE)
test -d $RUNDIR || mkdir -p $RUNDIR

# Start your Django Unicorn
# Programs meant to be run under supervisor should not daemonize themselves (do not use --daemon)
# exec /var/www/venv/bin/gunicorn ${DJANGO_WSGI_MODULE}:application \
exec /root/anaconda3/envs/ametcom_env/bin/gunicorn ${DJANGO_WSGI_MODULE}:application \
  --name $NAME \
  --workers $NUM_WORKERS \
  --user $USER \
  --bind=unix:$SOCKFILE \
  --log-level debug \
  --timeout 300
