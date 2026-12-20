# treat_pdf — Guía de usuario

*[Read in English](USER_GUIDE.md)*

treat_pdf **une** varios PDF en uno solo y **divide** un PDF en PDF más pequeños.
Todo se ejecuta en tu propio computador: tus archivos nunca se suben a internet.

---

## 1. Instalar y abrir la aplicación

**La aplicación (Mac y Windows)**

- **Mac** (Apple Silicon): `brew install --cask herneygarcia/tap/treat-pdf`, o descarga el zip desde [Releases](https://github.com/herneygarcia/treat_pdf/releases/latest).
- **Windows**: `scoop install herneygarcia/treat-pdf` (después de añadir el bucket), o descarga el `.exe` desde [Releases](https://github.com/herneygarcia/treat_pdf/releases/latest).
- **La primera vez** que la abres, tu computador avisa que la aplicación aún no está firmada. En Mac: **Ajustes del Sistema → Privacidad y seguridad → Abrir igualmente** (*Open Anyway*). En Windows: **Más información → Ejecutar de todas formas** (*More info → Run anyway*). Solo una vez.

Todos los detalles, incluido cómo actualizarla, quitarla y qué hacer si no abre, están en la [sección Install del README](../README.md#install) (en inglés).

Al abrir treat_pdf, la página aparece en su propia ventana. Al cerrar la ventana, la aplicación se cierra.

**O ejecútala desde el código fuente**

*Configuración inicial (solo una vez)*

1. Instala **uv** siguiendo las instrucciones de <https://docs.astral.sh/uv/getting-started/installation/>.
2. Abre una terminal en la carpeta `treat_pdf` y ejecuta:
   ```bash
   uv sync
   ```

*Cada vez que quieras usarla*

1. En una terminal, dentro de la carpeta `treat_pdf`, ejecuta:
   ```bash
   uv run uvicorn treat_pdf.api.app:app
   ```
   Espera hasta ver `Uvicorn running on http://127.0.0.1:8000`.
2. Abre esta dirección en tu navegador: **<http://127.0.0.1:8000/>**
3. Cuando termines, vuelve a la terminal y presiona **Ctrl + C** para detener la aplicación.

La página tiene dos ventanas, **Unir PDF** y **Dividir un PDF**. El botón **ES / EN** arriba a la derecha cambia entre español e inglés; la página recuerda tu elección.

---

## 2. Unir PDF

En la ventana **Unir PDF**:

1. Arrastra tus PDF al recuadro punteado, o haz clic en el recuadro para elegirlos. Puedes agregar más en cualquier momento.
2. Ordénalos. **El orden de la lista es el orden de las páginas en el resultado.**
   - Arrastra una fila hacia arriba o hacia abajo, o usa los botones **↑** y **↓**.
   - **×** quita un archivo de la lista.
3. Haz clic en el botón **Unir PDF** que está debajo de la lista.
4. Haz clic en **Descargar**. Obtendrás `merged.pdf`.

Si cambias la lista después de unir, el resultado anterior desaparece; así la descarga siempre corresponde a lo que ves.

---

## 3. Dividir un PDF

En la ventana **Dividir un PDF**:

1. Arrastra un PDF al recuadro punteado, o haz clic en el recuadro para elegirlo. Si eliges otro PDF, reemplaza al anterior; **×** lo quita.
2. En **¿Cómo quieres dividirlo?**, elige una opción:

| Quiero… | Opción | Luego |
|---|---|---|
| Sacar páginas específicas | **Rangos de páginas** | Escribe las páginas en **Páginas que quieres**, p. ej. `3-4` o `1-3,5` |
| Un archivo por cada página | **Cada página por separado** | No hay que escribir nada |
| Cortar cada N páginas | **Cada N páginas** | Escribe N en **Páginas por archivo (N)**, p. ej. `4` |

3. Lee la frase en azul: te dice si recibirás **un PDF** o un **ZIP** con varios.
4. Haz clic en **Dividir PDF** y luego en **Descargar**.

Solo se muestra y se usa la casilla de la opción que elegiste, así que un valor que quedó en otra opción no cambia el resultado.

### Cómo escribir los rangos

- `3-4`: páginas 3 a 4, en **un solo** archivo.
- `3,4`: página 3 y página 4, en **dos** archivos separados.
- `1-3,5,8-10`: tres archivos: páginas 1–3, página 5 y páginas 8–10.
- Las páginas empiezan en 1. Puedes usar espacios (`1 - 3, 5`). Cada parte separada por coma se convierte en su propio archivo, en el orden en que la escribes.

---

## 4. Recetas rápidas

| Objetivo | Opción | Escribe |
|---|---|---|
| Sacar las páginas 3–4 en un solo PDF | Rangos de páginas | `3-4` |
| Páginas 3 y 4 en PDF separados | Rangos de páginas | `3,4` |
| Quitar la primera página de un PDF de 10 páginas | Rangos de páginas | `2-10` |
| Quedarte solo con la última página de un PDF de 10 páginas | Rangos de páginas | `10` |
| Dividir un escaneo de 120 páginas en 4 capítulos | Rangos de páginas | `1-30,31-60,61-90,91-120` |
| Un archivo por página | Cada página por separado | — |
| Cortar en partes de 5 páginas | Cada N páginas | `5` |

> ¿No sabes cuántas páginas tiene tu PDF? Elige **Rangos de páginas**, escribe `999` y divide: el mensaje de error te dice el número de páginas.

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

## 7. Otra forma: el formulario `/docs` (opcional)

La aplicación también tiene un formulario sencillo en <http://127.0.0.1:8000/docs> (en inglés; solo si la ejecutas desde el código fuente: la aplicación de escritorio usa una dirección distinta cada vez). Hace lo mismo que la página, con nombres de campos técnicos:

- Unir: **POST /api/merge** → **Try it out** → un campo **files** por cada PDF (**Add string item** agrega otro) → **Execute** → **Download file**.
- Dividir: **POST /api/split** → **Try it out** → **file**, **mode** (`ranges`, `single_pages` o `every_n`) y **ranges** o **n** → **Execute** → **Download file**.

> ⚠️ En este formulario todos los campos están siempre visibles, pero **solo se usan los del modo elegido**. Por ejemplo, `mode = single_pages` con `ranges = 3-4` te entrega todas las páginas como archivos separados.

Este formulario necesita conexión a internet para mostrar su aspecto y botones (ver sección 9).

---

## 8. Cuando algo sale mal

En la página, un error aparece en un recuadro rojo: una explicación corta y qué hacer, con el mensaje exacto de la aplicación (en inglés) en letra pequeña debajo. Esto es lo que significa cada mensaje exacto:

| Mensaje (empieza con) | Qué significa | Qué hacer |
|---|---|---|
| `'archivo.pdf' is not a valid or readable PDF.` | El archivo está dañado, incompleto, vacío o no es realmente un PDF. | Ábrelo en tu lector de PDF. Si abre ahí, expórtalo o usa "imprimir como PDF" de nuevo y vuelve a intentar. |
| `'archivo.pdf' is encrypted and cannot be processed.` | El PDF necesita contraseña para abrirse. | Ábrelo con la contraseña en tu lector, guarda una copia sin contraseña y usa esa. |
| `Page 12 is out of range: the document has 10 page(s).` | Pediste una página que no existe. | Usa números de página hasta el número indicado. |
| `Invalid item 'x' at position 2…` | Algo en las páginas que escribiste no es una página ni un intervalo. | Usa solo números, `-` y `,`, p. ej. `1-3,5`. |
| `Empty item at position 2.` | Dos comas seguidas o una coma al final (`1,,3` o `1-3,`). | Quita la coma sobrante. |
| `Page range end (2) must not be before its start (4).` | Un intervalo está escrito al revés (`4-2`). | Escríbelo como `2-4`. |
| `No page ranges given.` *(formulario /docs o terminal)* | No se indicaron páginas para dividir por rangos. | Escribe las páginas que quieres. En la página, **Dividir PDF** sigue desactivado hasta que lo hagas. |
| `n is required when mode is every_n.` *(formulario /docs)* | Falta N. | Llena **n**. |
| `Chunk size must be 1 or more, got 0.` *(formulario /docs o terminal)* | N es 0 o negativo. | Usa 1 o más. La página no deja dividir hasta que N sea válido. |
| `'archivo.pdf' is larger than the 100 MB limit.` *(formulario /docs)* | El archivo es demasiado grande para la web. | Usa la terminal (sección 6); no tiene límite de tamaño. |
| `51 files were sent; the limit is 50.` *(formulario /docs)* | Demasiados archivos en una sola unión. | Únelos por grupos y luego une los resultados. |
| `… already exists (use --force to overwrite).` *(terminal)* | Ya existe un archivo resultado con ese nombre. | Elige otro nombre o carpeta, o agrega `--force`. |
| `Something went wrong on the server.` | Un problema inesperado en la aplicación. | Repórtalo, indicando qué estabas haciendo. |

La página también muestra estos mensajes propios, antes de enviar nada:

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| `Se omitió …: solo se pueden agregar archivos PDF.` | El nombre del archivo no termina en `.pdf`. | Elige un PDF. |
| `Se omitió …: pesa más de 100 MB.` | El archivo es demasiado grande para la página. | Usa la terminal (sección 6). |
| `Se omitió …: puedes unir hasta 50 archivos a la vez.` | La lista de Unir ya tiene 50 archivos. | Únelos por grupos y luego une los resultados. |
| `Se omitió …: puedes dividir un PDF a la vez.` | Arrastraste varios archivos a la ventana Dividir; se usó el primer PDF. | Divide los demás uno por uno. |
| **No se puede conectar con la aplicación** | La aplicación no está en ejecución (se cerró o se detuvo la terminal). | Iníciala de nuevo (sección 1) y recarga la página. |

---

## 9. Bueno saber

- **Límites en la página web y en `/docs`:** 100 MB por archivo, 50 archivos por unión. La terminal no tiene límites.
- **No se conservan en los resultados:** los marcadores (el panel de índice/esquema) ni las propiedades del documento como título y autor. Las páginas, incluidos sus enlaces, sí se conservan.
- **Protección:** un PDF que abre sin contraseña pero está protegido contra edición igual se puede unir y dividir. Los resultados **no** quedan protegidos.
- **Privacidad:** la aplicación solo escucha en tu propio computador (`127.0.0.1`). Nadie más en la red puede acceder a ella.
- **Internet:** la página web funciona **sin internet**: todo lo que necesita viene de tu computador. Solo el formulario `/docs` carga su aspecto y botones desde internet (cdn.jsdelivr.net), así que necesita conexión para mostrarse; tus PDF nunca se envían allí.
