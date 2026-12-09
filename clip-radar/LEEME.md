# Clip Radar: momentos, puntaje y títulos para clips

Funciona 100 % offline. Abrí `index.html` con doble clic en **Chrome** o **Edge**.

## Las 4 pestañas
1. **Buscar momentos.** Cargás el VOD y, si podés, **el chat** y **los subtítulos**. Encuentra los picos combinando dos señales: dónde el chat se acelera y se llena de KEKW / jaja / "clip" / ??? (la mejor señal) y dónde el audio sube por encima de lo normal. Cada candidato dice por qué lo eligió ("chat x5.8 · kekw, nooo"). Ajustás el corte de a 1 segundo (o con "Inicio acá / Fin acá") y lo exportás en **vertical 9:16** con texto gancho arriba y **subtítulos quemados** palabra por palabra. Podés exportar los N mejores de una vez. La exportación graba en tiempo real.
   - **Buscar frases:** escribís "no puede ser" y te lleva al momento exacto en que se dijo (busca en los subtítulos; si no hay, en el chat).
   - **VODs largos:** con el chat cargado, destildá "Usar audio" y analiza un stream de 6 h en segundos, sin el límite de tamaño.
2. **Puntaje del clip.** Respondés 11 preguntas (gancho, tendencia, frescura, protagonista, emoción, contexto, subtítulos, final, formato, texto, saturación) y te da un puntaje de 0 a 100, qué arreglar primero y el **riesgo de monetización**.
3. **Título y descripción.** Si mandás lo que se dice en el clip (botón "Usar para títulos"), arma títulos con la frase real más fuerte entre comillas. Genera 8 títulos, la descripción con crédito al creador y los hashtags, para TikTok o Shorts, con el límite de caracteres de cada uno.
4. **Mis resultados.** Guardás cada clip con su puntaje y a las 48 h cargás las vistas. Te muestra si el puntaje realmente predice algo **en tu canal**.

## Cómo conseguir el chat y los subtítulos
Necesitás [yt-dlp](https://github.com/yt-dlp/yt-dlp) o [TwitchDownloader](https://github.com/lay295/TwitchDownloader) (gratis).

- **YouTube (VOD de un directo):** chat y subtítulos automáticos:
  `yt-dlp --skip-download --write-subs --write-auto-subs --sub-langs "es.*,live_chat" ENLACE`
  Te deja un `.live_chat.json` (chat) y un `.vtt` (subtítulos).
- **Twitch:** en TwitchDownloader, *Chat Download* → formato **JSON** o **Text** con marca de tiempo relativa. Twitch no da subtítulos: usá los que genera CapCut y exportalos como `.srt`.
- **Video:** `yt-dlp -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 ENLACE`
- **Formato de texto propio:** una línea por mensaje: `[0:12:34] usuario: mensaje`.

Descargá solo contenido que tengas derecho a usar (tuyo, con permiso del creador o de una campaña de clipping).

## Límites (leelos)
- El puntaje es una regla general de clipping, **no** un modelo entrenado. Solo vale lo que diga la pestaña 4 con tus datos.
- No ve la imagen. Sin chat, solo escucha el volumen: un momento gracioso dicho en voz baja no lo encuentra.
- El chat reacciona tarde (por defecto se descuentan 6 s). Si los cortes te quedan corridos, ajustá "Retraso del chat".
- Analizar el audio de archivos de más de ~1,5 GB puede colgar el navegador: usá solo el chat o cortá el VOD.
- Los subtítulos quemados reparten las palabras en parejo dentro de cada línea, así que pueden ir un poco adelantados o atrasados. Para sincronización perfecta, usá CapCut.
- No sabe qué es tendencia hoy: eso lo tenés que mirar vos en TikTok y YouTube.
- Monetización: un clip recortado sin aporte propio cuenta como "contenido reutilizado" en YouTube y no entra en los pagos de TikTok (que además pide videos de más de 1 minuto). Revisá las políticas vigentes.
