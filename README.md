CrediWeb - Sistema de Gestión de Préstamos

Aplicación web desarrollada con Django 5, PostgreSQL y Docker para la simulación, solicitud y administración de préstamos personales.

## Requisitos previos

Git https://git-scm.com/
* [Docker Desktop](https://www.docker.com/products/docker-desktop/) (instalado y en ejecución)

## Instalación y ejecución rápida con Docker

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/velazquez21594-beep/sistema-prestamos.git

2. Construir y levantar los contenedores:
docker compose up --build -d

3. Crear un usuario administrador (Superuser):
docker compose exec web python manage.py createsuperuser

4. Acceder al sistema desde el navegador:
Portal principal y clientes: http://localhost:8000/
Registro de nuevos clientes: http://localhost:8000/registro/
Panel de administración: http://localhost:8000/admin/