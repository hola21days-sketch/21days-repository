# Web de 21DAYS (21daysagency.com)

- `web/` es la web publicada en Vercel (proyecto «21days-web», carpeta raíz `web`).
- `web-src/` tiene los textos del blog (`posts.json`, cada artículo con su `publish_date`), las páginas de servicio, ciudad y catalán (`pages.json`) y el script que las monta.

## Publicación programada del blog
`python3 web-src/build_content.py web-src web AAAA-MM-DD` publica los artículos cuya fecha ya ha llegado, rehace el índice del blog y el sitemap. Después basta con hacer commit y push de `web/`: Vercel lo publica solo.

## Seguidores de los clientes (cada mes)
`seguidores.json` guarda lo que la web muestra ahora (seguidores de Instagram, crecimiento, fecha y último mes de las gráficas) y el id de cada cliente en Metricool.
Cada mes: pide a Metricool `IGEV01` y `TKEV07` de cada cliente (desde el día 1 del mes siguiente a `grafica_ultimo_mes` hasta hoy), guarda cada respuesta como `<slug>.json` en una carpeta y ejecuta `python3 web-src/actualizar_seguidores.py <carpeta>`. Cambia los números en `web/` y `web-src/`, la fecha de los datos y añade los meses cerrados a las gráficas. Si un número no cuadra, deja ese cliente como estaba y lo avisa.
