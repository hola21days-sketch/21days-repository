# Web de 21DAYS (21daysagency.com)

- `web/` es la web publicada en Vercel (proyecto «21days-web», carpeta raíz `web`).
- `web-src/` tiene los textos del blog (`posts.json`, cada artículo con su `publish_date`), las páginas de servicio, ciudad y catalán (`pages.json`) y el script que las monta.

## Publicación programada del blog
`python3 web-src/build_content.py web-src web AAAA-MM-DD` publica los artículos cuya fecha ya ha llegado, rehace el índice del blog y el sitemap. Después basta con hacer commit y push de `web/`: Vercel lo publica solo.
