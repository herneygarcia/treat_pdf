# treat_pdf — Guía de usuario

*[Read in English](USER_GUIDE.md)*

treat_pdf **une** varios PDF en uno solo y **divide** un PDF en PDF más pequeños.
Todo se ejecuta en tu propio computador: tus archivos nunca se suben a internet.

---

## 1. Iniciar la aplicación

**Configuración inicial (solo una vez)**

1. Instala **uv** siguiendo las instrucciones de <https://docs.astral.sh/uv/getting-started/installation/>.
2. Abre una terminal en la carpeta `treat_pdf` y ejecuta:
   ```bash
   uv sync
   ```

**Cada vez que quieras usarla**

1. En una terminal, dentro de la carpeta `treat_pdf`, ejecuta:
   ```bash
   uv run uvicorn treat_pdf.api.app:app
   ```
   Espera hasta ver `Uvicorn running on http://127.0.0.1:8000`.
2. Abre esta dirección en tu navegador: **<http://127.0.0.1:8000/docs>**
3. Cuando termines, vuelve a la terminal y presiona **Ctrl + C** para detener la aplicación.

> La página `/docs` es un formulario sencillo incluido en la aplicación (en inglés). Pronto habrá una página web más amigable; esta guía se actualizará cuando esté lista.

---

## 2. Unir PDF

1. Haz clic en **POST /api/merge** para abrirlo y luego en **Try it out**.
2. En **files**, haz clic en **Choose File** y elige el primer PDF. Haz clic en **Add string item** para agregar otro campo y elige ahí el siguiente PDF. Repite para cada archivo.
   **El orden de los campos es el orden de las páginas en el resultado.**
3. Haz clic en **Execute**.
4. En **Responses**, haz clic en **Download file**. Obtendrás `merged.pdf`.

---

## 3. Dividir un PDF

1. Haz clic en **POST /api/split** y luego en **Try it out**.
2. En **file**, elige tu PDF.
3. En **mode**, elige **el tipo de división que quieres**. Luego llena **solo** el campo que usa ese modo:

| Quiero… | mode | Llena | No toques |
|---|---|---|---|
| Sacar páginas específicas | `ranges` | **ranges**, p. ej. `3-4` o `1-3,5` | n |
| Un archivo por cada página | `single_pages` | nada | ranges, n |
| Cortar cada N páginas | `every_n` | **n**, p. ej. `4` | ranges |

4. Haz clic en **Execute** y luego en **Download file**.

> ⚠️ **El modo es el que decide.** Los campos que no corresponden al modo elegido se ignoran.
> Por ejemplo, `mode = single_pages` con `ranges = 3-4` te entrega **todas las páginas** como archivos separados.
> Si quieres las páginas 3-4, el modo debe ser `ranges`.

### Cómo escribir los rangos

- `3-4`: páginas 3 a 4, en **un solo** archivo.
- `3,4`: página 3 y página 4, en **dos** archivos separados.
- `1-3,5,8-10`: tres archivos: páginas 1–3, página 5 y páginas 8–10.
- Las páginas empiezan en 1. Puedes usar espacios (`1 - 3, 5`). Cada parte separada por coma se convierte en su propio archivo, en el orden en que la escribes.

---

## 4. Recetas rápidas

| Objetivo | mode | ranges / n |
|---|---|---|
| Sacar las páginas 3–4 en un solo PDF | `ranges` | ranges = `3-4` |
| Páginas 3 y 4 en PDF separados | `ranges` | ranges = `3,4` |
| Quitar la primera página de un PDF de 10 páginas | `ranges` | ranges = `2-10` |
| Quedarte solo con la última página de un PDF de 10 páginas | `ranges` | ranges = `10` |
| Dividir un escaneo de 120 páginas en 4 capítulos | `ranges` | ranges = `1-30,31-60,61-90,91-120` |
| Un archivo por página | `single_pages` | — |
| Cortar en partes de 5 páginas | `every_n` | n = `5` |

> ¿No sabes cuántas páginas tiene tu PDF? Prueba `ranges = 999`: el mensaje de error te dice el número de páginas.

---

## 5. Qué recibes

- **Un solo archivo resultante** → descargas un **PDF**.
- **Dos o más archivos** → descargas **`split.zip`**. Ábrelo para encontrar los PDF.

**Los nombres de archivo** salen del nombre de tu archivo original:

| Original | Resultado | Nombre |
|---|---|---|
| `informe.pdf` (9 páginas) | página 5 | `informe_p5.pdf` |
| `informe.pdf` (9 páginas) | páginas 3–4 | `informe_p3-4.pdf` |
| `informe.pdf` (120 páginas) | página 5 | `informe_p005.pdf`. Se agregan ceros para que los archivos queden ordenados por página. |
| `informe.pdf` | el mismo rango dos veces | `informe_p3-4.pdf`, `informe_p3-4_2.pdf` |

Las tildes y la ñ se conservan (`año.pdf` → `año_p1.pdf`).

---

## 6. Usar la terminal (opcional)

Si prefieres escribir comandos, ejecútalos dentro de la carpeta `treat_pdf`:

```bash
uv run treat-pdf merge a.pdf b.pdf -o resultado.pdf
uv run treat-pdf split informe.pdf --ranges "3-4" -d carpeta_salida
uv run treat-pdf split informe.pdf --single-pages -d carpeta_salida
uv run treat-pdf split informe.pdf --every 5 -d carpeta_salida
```

- Al dividir, cada resultado se guarda como un PDF independiente en la carpeta (sin ZIP). La carpeta se crea si no existe.
- Los archivos existentes **nunca se sobrescriben**, a menos que agregues `--force`.
- `uv run treat-pdf --help` muestra todas las opciones.

---

## 7. Cuando algo sale mal

La aplicación te dice qué salió mal. Los mensajes están en inglés. Esto es lo que significa cada uno y qué hacer:

| Mensaje (empieza con) | Qué significa | Qué hacer |
|---|---|---|
| `'archivo.pdf' is not a valid or readable PDF.` | El archivo está dañado, incompleto, vacío o no es realmente un PDF. | Ábrelo en tu lector de PDF. Si abre ahí, expórtalo o usa "imprimir como PDF" de nuevo y vuelve a intentar. |
| `'archivo.pdf' is encrypted and cannot be processed.` | El PDF necesita contraseña para abrirse. | Ábrelo con la contraseña en tu lector, guarda una copia sin contraseña y usa esa. |
| `Page 12 is out of range: the document has 10 page(s).` | Pediste una página que no existe. | Usa números de página hasta el número indicado. |
| `Invalid item 'x' at position 2…` | Algo en **ranges** no es una página ni un intervalo. | Usa solo números, `-` y `,`, p. ej. `1-3,5`. |
| `Empty item at position 2.` | Dos comas seguidas o una coma al final (`1,,3` o `1-3,`). | Quita la coma sobrante. |
| `No page ranges given.` | El modo es `ranges` pero **ranges** está vacío. | Escribe las páginas que quieres. |
| `Page range end (2) must not be before its start (4).` | Un intervalo está escrito al revés (`4-2`). | Escríbelo como `2-4`. |
| `n is required when mode is every_n.` | El modo es `every_n` pero **n** está vacío. | Llena **n**. |
| `Chunk size must be 1 or more, got 0.` | **n** es 0 o negativo. | Usa 1 o más. |
| `'archivo.pdf' is larger than the 100 MB limit.` | El archivo es demasiado grande para el formulario web. | Usa la terminal (sección 6); no tiene límite de tamaño. |
| `51 files were sent; the limit is 50.` | Demasiados archivos en una sola unión. | Únelos por grupos y luego une los resultados. |
| `… already exists (use --force to overwrite).` *(terminal)* | Ya existe un archivo resultado con ese nombre. | Elige otro nombre o carpeta, o agrega `--force`. |
| `Something went wrong on the server.` | Un problema inesperado en la aplicación. | Repórtalo, indicando qué estabas haciendo. |

---

## 8. Bueno saber

- **Límites del formulario web:** 100 MB por archivo, 50 archivos por unión. La terminal no tiene límites.
- **No se conservan en los resultados:** los marcadores (el panel de índice/esquema) ni las propiedades del documento como título y autor. Las páginas, incluidos sus enlaces, sí se conservan.
- **Protección:** un PDF que abre sin contraseña pero está protegido contra edición igual se puede unir y dividir. Los resultados **no** quedan protegidos.
- **Privacidad:** la aplicación solo escucha en tu propio computador (`127.0.0.1`). Nadie más en la red puede acceder a ella.
- **Internet para la página `/docs`:** el aspecto y los botones del formulario se cargan desde internet (cdn.jsdelivr.net), así que esa página necesita conexión para mostrarse. Tus PDF se procesan solo en tu computador y nunca se envían allí. ¿Sin conexión? Usa la terminal (sección 6).
