# Instrucciones para recompilar WhatsAppBot.exe

Guía para recompilar el bot en Windows utilizando PowerShell, Python y PyInstaller.

## 1. Entrar a la carpeta del proyecto

Abre PowerShell y entra a la carpeta raíz donde se encuentran `main.py` y `WhatsAppBot.spec`.

Ejemplo (ajusta la ruta a la ubicación real de tu proyecto):

```powershell
cd "C:\Users\TU_USUARIO\Documents\Trabajo - Proyectos\WhatsApp - Bots"
```

Comprueba que estás en la carpeta correcta:

```powershell
Get-ChildItem
```

Deberías ver archivos como `main.py`, `WhatsAppBot.spec` y la carpeta `runtime`.

## 2. Cerrar procesos anteriores

Cierra la interfaz de WhatsAppBot y los procesos de Appium que pertenezcan al bot.

Puedes revisar los procesos con:

```powershell
Get-Process appium,node -ErrorAction SilentlyContinue
```

No cierres procesos de Node que pertenezcan a otros programas.

## 3. Borrar la caché antigua de Appium

En este proyecto, una caché antigua de Appium llegó a conservar una ruta de extensiones obsoleta.

Elimina únicamente esta carpeta si existe:

```powershell
Remove-Item -Recurse -Force ".\runtime\appium\node_modules\.cache\appium" -ErrorAction SilentlyContinue
```

Comprueba que ya no existe:

```powershell
Test-Path ".\runtime\appium\node_modules\.cache\appium"
```

El resultado esperado es:

```text
False
```

**Importante:** no borres `runtime\appium\node_modules` completo. Esa carpeta contiene Appium y el driver UiAutomator2 necesarios para el runtime local.

## 4. Borrar las compilaciones anteriores

Desde la raíz del proyecto, ejecuta:

```powershell
Remove-Item -Recurse -Force ".\build" -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force ".\dist" -ErrorAction SilentlyContinue
```

Esto elimina las salidas anteriores de PyInstaller, pero conserva el código fuente y la carpeta `runtime` de la raíz.

No borres `WhatsAppBot.spec`.

## 5. Verificar Python y PyInstaller

Si utilizas un entorno virtual llamado `.venv`, actívalo:

```powershell
.\.venv\Scripts\Activate.ps1
```

Si no existe, omite este paso.

Verifica las versiones:

```powershell
python --version
python -m PyInstaller --version
```

Si PyInstaller no está instalado en el entorno activo:

```powershell
python -m pip install pyinstaller
```

Utiliza el mismo entorno de Python con el que compilaste la versión funcional. No cambies de versión ni reinstales todas las dependencias sin necesidad.

## 6. Recompilar con el archivo SPEC

Ejecuta desde la raíz del proyecto:

```powershell
python -m PyInstaller --noconfirm --clean ".\WhatsAppBot.spec"
```

Espera a que PyInstaller termine.

El argumento `--clean` limpia las cachés de PyInstaller, pero **no sustituye la limpieza de la caché de Appium** realizada en el paso 3.

Si aparece un error, guarda el mensaje completo antes de continuar.

## 7. Revisar la salida

La compilación anterior generaba los archivos en:

```text
dist\whatsappbot\
```

Comprueba el contenido:

```powershell
Get-ChildItem ".\dist\whatsappbot"
```

Deberías encontrar el ejecutable y posiblemente la carpeta `_internal`. El nombre exacto del EXE depende de la configuración del archivo SPEC.

## 8. Comprobar y copiar el runtime

El EXE utiliza un runtime local de Node, Appium y Android.

La estructura esperada es similar a esta, con `runtime` al mismo nivel que el ejecutable:

```text
dist\
└── whatsappbot\
    ├── whatsappbot.exe
    ├── _internal\
    └── runtime\
        ├── node\
        │   └── node.exe
        ├── appium\
        │   └── node_modules\
        └── android\
            ├── platform-tools\
            │   └── adb.exe
            └── build-tools\
```

Comprueba las carpetas:

```powershell
Test-Path ".\dist\whatsappbot\runtime"
Test-Path ".\runtime\node\node.exe"
Test-Path ".\runtime\android\platform-tools\adb.exe"
Test-Path ".\runtime\appium\node_modules"
```

Si el runtime existe en la raíz, pero no en `dist\whatsappbot`, y el SPEC no lo copia automáticamente, ejecuta:

```powershell
Copy-Item ".\runtime" ".\dist\whatsappbot\runtime" -Recurse -Force
```

Si ya existe dentro de `dist` y necesitas reemplazarlo por el runtime de la raíz, ejecuta:

```powershell
Remove-Item -Recurse -Force ".\dist\whatsappbot\runtime" -ErrorAction SilentlyContinue
Copy-Item ".\runtime" ".\dist\whatsappbot\runtime" -Recurse -Force
```

Hazlo solo si confirmaste que el runtime de la raíz está completo y es el correcto.

**Importante:** no copies `runtime` dentro de `_internal`. La configuración actual del proyecto espera encontrarlo junto al EXE, salvo que hayas modificado expresamente las rutas.

Verifica los componentes importantes:

```powershell
Test-Path ".\dist\whatsappbot\runtime\node\node.exe"
Test-Path ".\dist\whatsappbot\runtime\android\platform-tools\adb.exe"
Test-Path ".\dist\whatsappbot\runtime\appium\node_modules\appium"
```

Los tres deberían devolver `True`.

## 9. Probar el ejecutable

Ejecuta el programa desde PowerShell para poder observar posibles errores:

```powershell
.\dist\whatsappbot\whatsappbot.exe
```

Si el nombre del ejecutable es distinto, utiliza el que aparezca en la carpeta.

Prueba en este orden:

1. La interfaz abre correctamente.
2. ADB detecta el dispositivo Android.
3. Appium inicia utilizando el runtime local.
4. WhatsApp se abre y el bot puede regresar a la lista de chats.
5. Ejecuta primero una prueba que no envíe mensajes.
6. Después, prueba una secuencia real con un chat controlado.
7. Comprueba que se generan el documento Word y las capturas, y que los nombres de las capturas no se sobrescriben.

No hagas una prueba de envío real en grupos grandes hasta confirmar que la secuencia, los reintentos y los reportes funcionan correctamente.

## 10. Solución de problemas

### A. El EXE no encuentra ADB

Comprueba que exista:

```text
dist\whatsappbot\runtime\android\platform-tools\adb.exe
```

Revisa que `rutas.py` construya la ruta `runtime` relativa a la carpeta del EXE.

No basta con tener ADB instalado globalmente si quieres que el programa sea portable.

### B. Appium usa una ruta antigua

1. Cierra el programa.
2. Repite el paso 3 para borrar `runtime\appium\node_modules\.cache\appium`.
3. Confirma que el runtime incluya Appium y UiAutomator2.
4. Recompila y prueba nuevamente.

### C. Falta runtime dentro de dist

Revisa `WhatsAppBot.spec` para confirmar si copia el runtime automáticamente. Si no lo hace, realiza el paso 8.

### D. PyInstaller falla

Guarda el error completo y anota los resultados de:

```powershell
python --version
python -m PyInstaller --version
```

No borres otras carpetas al azar.

---

## Resumen rápido de recompilación

Con el bot cerrado y PowerShell ubicado en la raíz del proyecto:

```powershell
# 1. Borrar caché de extensiones de Appium
Remove-Item -Recurse -Force ".\runtime\appium\node_modules\.cache\appium" -ErrorAction SilentlyContinue

# 2. Limpiar compilaciones anteriores
Remove-Item -Recurse -Force ".\build" -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force ".\dist" -ErrorAction SilentlyContinue

# 3. Recompilar
python -m PyInstaller --noconfirm --clean ".\WhatsAppBot.spec"

# 4. Comprobar la salida
Get-ChildItem ".\dist\whatsappbot"
```

Si el SPEC no incluye el runtime, cópialo junto al EXE:

```powershell
Copy-Item ".\runtime" ".\dist\whatsappbot\runtime" -Recurse -Force
```

Por último, ejecuta el EXE y comprueba ADB, Appium, WhatsApp, el modo de prueba sin envío y los reportes.