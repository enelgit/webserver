# Web Server - FastAPI

Servicio web convertido de Perl a Python con FastAPI, manteniendo todas las funcionalidades originales.

## Características

Este servicio proporciona endpoints para:

- **Básculas** (`/weighting_read_kg`, `/scale_read`) - Lectura de peso desde básculas
- **Sistema Aena** (`/savia`) - Escritura al sistema Aena
- **Caja registradora** (`/open_cashbox`) - Apertura de cajón de efectivo
- **Códigos de país** (`/codnac`) - Búsqueda de códigos de país
- **Gestión** (`/manager`) - Operaciones de gestión
- **Tickets** (`/ticket`) - Operaciones con tickets
- **Datáfono** (`/datafono`) - Operaciones con terminal de pago
- **Respaldo** (`/backupTransacciones`) - Respaldo de transacciones
- **Health checks** (`/hello`, `/handshake`, `/status_json`) - Endpoints de estado

## Requisitos

- Python 3.8 o superior
- Scripts de mantenimiento en `/opt/maintenance/` (scale.pl, writeAena.pl, etc.)

## Instalación

1. Crear un entorno virtual:
```bash
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

## Ejecución

### Modo de desarrollo
```bash
python webserver.py
```

### Modo de producción con Uvicorn
```bash
uvicorn webserver:app --host 0.0.0.0 --port 8069
```

### Modo de producción con múltiples workers
```bash
uvicorn webserver:app --host 0.0.0.0 --port 8069 --workers 4
```

## Endpoints

### GET /hello
Endpoint de ping simple.
- **Respuesta**: `"ping"`

### POST /handshake
Handshake JSON-RPC.
- **Respuesta**: `{"result": true, "id": <id>, "jsonrpc": "2.0"}`

### GET /weighting_read_kg
Lectura de peso desde báscula con soporte JSONP.
- **Parámetros**: `jsonp` (opcional)
- **Respuesta**: `{"result": <peso>}` o `jsonp({"result": <peso>})`

### POST /scale_read
Lectura de báscula en formato JSON-RPC.
- **Respuesta**: `{"result": {"weight": <peso>, "unit": "kg", "info": "ok"}, "id": <id>, "jsonrpc": "2.0"}`

### POST /status_json
Estado de periféricos (escáner, báscula, impresora).
- **Respuesta**: JSON con estado de dispositivos

### POST /open_cashbox
Abre el cajón de efectivo.

### GET /codnac
Búsqueda de código de país.
- **Parámetros**: `tecleo`

### GET /manager
Operaciones de gestión.
- **Parámetros**: `action`, `nombre`, `valor`

### GET /ticket
Operaciones con tickets.
- **Parámetros**: `action`, `database`, `nombre`

### GET /datafono
Operaciones con terminal de pago.
- **Parámetros**: `action`, `cantidad`, `database`, `ticket`

### GET /backupTransacciones
Respaldo de transacciones.

### POST /savia
Escritura al sistema Aena.

## CORS

El servicio tiene CORS habilitado para todos los orígenes (`*`), igual que el servicio Perl original.

## Diferencias con la versión Perl

1. **Framework moderno**: Usa FastAPI en lugar de manejo directo de sockets
2. **Validación automática**: FastAPI proporciona validación de parámetros
3. **Documentación interactiva**: Disponible en `/docs` (Swagger UI) y `/redoc`
4. **Type hints**: Código Python con type hints para mejor mantenibilidad
5. **Async support**: Preparado para operaciones asíncronas si es necesario

## Documentación interactiva

Una vez que el servidor esté ejecutándose, puedes acceder a:

- **Swagger UI**: http://localhost:8069/docs
- **ReDoc**: http://localhost:8069/redoc

## Notas

- El servicio mantiene la misma funcionalidad que el original en Perl
- Todos los scripts externos en `/opt/maintenance/` deben estar presentes
- El puerto por defecto es 8069 (mismo que el original)
