# Herramientas de entrega

Scripts sin dependencias (Node 22 o más). No forman parte de la app.

## `capturas.mjs` — capturas para Devpost (F1-5)
Abre Edge sin ventana, ingresa al panel, planifica la ruta, pide la clasificación de un dosaje de 11.9 g/dL en Tamburco y sube la foto de un plato con el código `K-DEMO1`.

```bash
node tools/capturas.mjs https://kallpa-ieq6.onrender.com "<token del panel>" ruta/al/plato.jpg docs/capturas
```
Genera `01-app-familia.png`, `02-panel-salud.png`, `04-clasificacion-hb.png` y `05-ingreso-panel.png`. Al final informa los mosaicos del mapa que fallaron y los errores de JavaScript (deben ser 0). Si Edge está en otra ruta, defínanla en la variable `EDGE`.

- El token se pasa como argumento: **nunca** lo escriban en un archivo del repo.
- La foto debe ser **del equipo** (sin personas, sin documentos): las fotos de internet tienen derechos de autor.
- Registra una comida real en `K-DEMO1`. No confirma el dosaje.

## `prueba-fotos.mjs` — prueba en lote de fotos de platos (F1-4)
```bash
node tools/prueba-fotos.mjs https://kallpa-ieq6.onrender.com carpeta-de-fotos resultados.md
```
Sube cada foto como comida de `K-DEMO1` y arma una tabla con los alimentos detectados, el hierro, el puntaje, la confianza y el tiempo. La columna "¿Acertó?" se llena a mano.

Las fotos se envían al proveedor de IA: **solo platos**, nunca personas ni documentos.
