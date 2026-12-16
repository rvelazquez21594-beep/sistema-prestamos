# CrediWeb — Sistema de Simulación y Gestión de Préstamos Personales

Plataforma web desarrollada en Django y Docker para simular créditos, gestionar solicitudes con validación de documentos y dar seguimiento a pagos semanales.

---

## 1. Instalación y Arranque del Proyecto

1. **Clonar el repositorio:**
   ```bash
   git clone [https://github.com/rvelazquez21594-beep/sistema-prestamos.git](https://github.com/rvelazquez21594-beep/sistema-prestamos.git)
   cd sistema-prestamos

    Construir y levantar los contenedores con Docker: 
   docker compose up --build -d

    Aplicar las migraciones de la base de datos:
   docker compose exec web python manage.py migrate

   Crear un usuario Administrador (Superusuario):
   docker compose exec web python manage.py createsuperuser

   2. Configuración Inicial Obligatoria (Agregar Plazos)
Antes de que los clientes puedan simular o solicitar préstamos, el administrador debe registrar al menos un plan de financiamiento:

Ingresa al panel de administración en: http://localhost:8000/admin/

Inicia sesión con las credenciales del superusuario creado en el paso anterior.

En la sección PRESTAMOS, haz clic en Planes de Plazo -> Añadir plan de plazo.

Configura los planes deseados (por ejemplo):

Plan 1: 12 semanas — Tasa de interés: 15.00%

Plan 2: 24 semanas — Tasa de interés: 25.00%

Plan 3: 42 semanas — Tasa de interés: 32.00%

Guarda los cambios. A partir de este momento aparecerán disponibles en el simulador y en el formulario de solicitud.

3. Flujo de Prueba Completo (Cliente y Administrador)
Registro y Solicitud (Rol Cliente):

Abre http://localhost:8000/registro/ y crea una cuenta nueva.

Entra a Mi Cuenta (http://localhost:8000/mi-cuenta/), llena el formulario Solicitar Nuevo Préstamo (seleccionando un plazo, monto, motivo, archivo INE y dirección completa) y envía la solicitud.

Aprobación y Registro de Abonos (Rol Administrador):

Entra a http://localhost:8000/admin/prestamos/prestamo/, selecciona la solicitud pendiente y usa la acción Aprobar préstamos seleccionados (o cámbiala a Activo y guarda).

Para simular pagos semanales, entra a Abonos -> Añadir abono, selecciona el préstamo activo e ingresa el monto abonado; el saldo pendiente y el progreso de liquidación se actualizarán automáticamente.