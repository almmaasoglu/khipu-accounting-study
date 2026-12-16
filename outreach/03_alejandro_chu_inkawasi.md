# Outreach 03 — Dr. Alejandro Chu (Inkawasi / UNMSM)

**To:** Dr. Alejandro Chu (Universidad Nacional Mayor de San Marcos / Proyecto Arqueológico Incahuasi)  
**Subject (EN):** Possible 9-cord feeder link in Unidad 20N: `UR278` (`#13833-2014`, UE 16) → `UR266` (UE 12) & `UR275` (UE 19)  
**Asunto (ES):** Posible relación contable en la Unidad 20N de Inkawasi: `UR278` (`#13833-2014`, UE 16) → `UR266` (UE 12) y `UR275` (UE 19)

---

## English Version

Dear Dr. Chu,

I am writing to share a concrete numerical finding from the Inkawasi peanut-cache khipus excavated in Sector A, Subsector 1, U.A. 4, Unidad 20N, and to ask whether this link is already recorded in unpublished excavation notes or ongoing Proyecto Arqueológico Incahuasi studies before we prepare a public preprint.

Using an automated inter-khipu alignment and auditing pipeline over the Open Khipu Repository (`khipu.db`, v2.1.0), we noticed that **`KH0517` (`UR278`, `#13833-2014`, UE 16)** aligns sequentially across **21 consecutive data groups** with the published matching pair **`KH0502` (`UR266`, `#13829`, UE 12)** and **`KH0514` (`UR275`, `#13836-2014`, UE 19)**. In Urton & Chu (2015, *Latin American Antiquity* 26(4):512–529, Appendix I), `UR266 ↔ UR275` is explicitly noted (along with magnitude similarity on `UR273B`), while `UR278` is described only as sets of 9 cords carrying low three-digit values (`100s–500s`).

When the 9-cord groups of `KH0517` (`G1–G20` and `G22`, separated by the single-cord structural divider `G21`, `ord 179`, `CORD_NOTES = 'threaded inside of primary cord'`) are summed in order, every one of the 21 groups corresponds 1-to-1 to the cluster leaders of `KH0502` (and from `G5` onward, `KH0514`):

- **11 exact matches:** `G1 = 3618`, `G2 = 1506`, `G3 = 1384`, `G4 = 2919`, `G6 = 2089`, `G7 = 1842`, `G8 = 1876`, `G10 = 2229`, `G12 = 4273`, `G15 = 2950`, `G17 = 1278`. (Ten of these eleven 4-digit numbers occur on zero other khipus anywhere in OKR; randomly shuffling `KH0517`'s own `150` pendants across the same group sizes in `200,000` trials yields at most `3/17` matches, never `≥4`, and under a leave-out empirical 4-digit head null the alignment clears a `53.17M` Bonferroni correction at `p ≤ 6.40 × 10⁻¹³` for `k=10` heads / `≤ 5.78 × 10⁻¹⁵` for `k=11`.)
- **4 groups off by `±1` linked directly to physical `L+E(1)` compound knots:**
  - `G14`: `3095` vs. `3096` — on *both* `KH0502 #69` (`CORD_ID 3053740`) and `KH0514 #45` (`3055888`), `3096` is physically tied as `3095` (`Sx3 + Sx9 + L(5)`) plus a separate `E(1)` figure-eight knot below it.
  - `G18`: `2115` (with `L(5)+E(1)` on `#159`, `3056410`) vs. `KH0502 #86` (`3053757`) = `2114` — and `KH0502 #86` carries a `YB` subsidiary (`3053821`) of **`94`**, reconciling `KH0514 #66` (`2020 + 94 = 2114`).
  - `G20`: `2105` (two `L+E(1)` knots on `#176` and `#177`) vs. `2106`.
  - `G22`: `1654` (`L(7)+E(1)` on `#180`, `3056431`) vs. `1653` on both `KH0502 #101` and `KH0514 #82`.
- **4 shortfalls explained directly by recorded cord breaks or `untied` notes:** `G5` (`3293` vs. `3317`, `−24`: `#45` broken at `6.5 cm` below `300`), `G9` (`3243` vs. `3249`, `−6`: `#77 = 340` has `CORD_NOTES = 'untied'`), `G11` (`2749` vs. `3320`, `−571`: broken stubs `#95, #99` + `#93` `untied`), and `G16` (`1234` vs. `2275`, `−1041`: `6` cords present with two empty stubs `#140, #141`).
- **2 exact hundreds-place offsets:** `G13` (`2533` vs. `2633`, `−100`) and `G19` (`1888` vs. `1588`, `+300`, a 10-cord group).
- **3-tier accounting closure via `KH0514`'s Level-2 subsidiaries:** Including `KH0514`'s `13` Level-2 subsidiaries restores exact single-unit balance between the `KH0517`-matched gross leaders and `KH0514`'s followers (including the fixed `47`-unit deduction analyzed in Urton & Chu 2019): `KH0514` Cl. 3 (`= KH0517 G7`; `+11` `AB` sub `3055957` closes `−11 → 0`) and Cl. 4 (`= KH0517 G8`; `+34` `D0` sub `3055958` closes `−34 → 0`), alongside `KH0514` Cl. `8, 10, 16, 17` already closing at `0`, while the remaining small negative gaps (`KH0514` Cl. `5: −10`, Cl. `6: −10`, Cl. `7: −44`, Cl. `12: −12` with `+9` `AB` sub) coincide with broken dark-brown (`KB`/`MB`) subsidiary stubs (`3055959–3055962, 3055965`).

*(As a cautious note, numerical identity establishes shared quantities across the three khipus without by itself proving whether `UR278` was knotted before or audited from `UR266`/`UR275`. We also noticed that a fourth specimen from the same Unidad 20N cache—`KH0506` / `UR269` / `#13828`, UE 11—shares `6` exact 4-digit values and `46/47`-unit deductions out of sequence.)*

Before we finalize a preprint, may I ask:
1. Had `UR278` (`#13833-2014`) already been connected to `UR266` and `UR275` in unpublished field records, student theses, or ongoing analyses from your project?
2. Should field photographs or recording sheets be readily accessible, would you have any insight on the `L+E(1)` compound knots or the `G13` (`−100`) / `G19` (`+300`) discrepancies?

Full group-by-group reconciliation tables and code are available here: [Link to live research essay / GitHub repo].

With sincere thanks and respect for your work at Inkawasi,  
Alim Maasoglu  
[Affiliation / Independent Researcher]  
[Contact Email]

---

## Versión en Español

Estimado Dr. Chu:

Me dirijo a usted con el mayor respeto para compartir un hallazgo numérico puntual sobre los *khipus* del depósito de maní excavados en el Sector A, Subsector 1, U.A. 4, Unidad 20N de Inkawasi, y consultarle si este vínculo ya figuraba en registros de campo inéditos o en estudios en curso del Proyecto Arqueológico Incahuasi antes de finalizar un *preprint* público.

Mediante un análisis computacional sistemático de alineamiento y auditoría sobre la base de datos del Open Khipu Repository (`khipu.db`, v2.1.0), observamos que **`KH0517` (`UR278`, `#13833-2014`, UE 16)** se alinea de manera consecutiva a lo largo de **21 grupos de datos** con el par ya publicado **`KH0502` (`UR266`, `#13829`, UE 12)** y **`KH0514` (`UR275`, `#13836-2014`, UE 19)**. En el Apéndice I de Urton y Chu (2015, *Latin American Antiquity* 26(4):512–529), se consigna explícitamente la correspondencia `UR266 ↔ UR275` (así como la similitud de magnitudes en `UR273B`), mientras que `UR278` se describe únicamente como series de 9 cuerdas con valores bajos de tres dígitos (`100s–500s`).

Al sumar en orden los grupos de 9 cuerdas de `KH0517` (`G1–G20` y `G22`, separados por la cuerda divisoria individual `G21`, `ord 179`, anotada como `threaded inside of primary cord`), los 21 grupos corresponden uno a uno con las cuerdas iniciales (líderes de grupo) de `KH0502` y, a partir de `G5`, de `KH0514`:

- **11 coincidencias exactas:** `G1 = 3618`, `G2 = 1506`, `G3 = 1384`, `G4 = 2919`, `G6 = 2089`, `G7 = 1842`, `G8 = 1876`, `G10 = 2229`, `G12 = 4273`, `G15 = 2950` y `G17 = 1278`. (Diez de estos once números de cuatro cifras no aparecen en ningún otro *khipu* de todo el OKR; al permutar aleatoriamente las `150` cuerdas colgantes de `KH0517` en `200,000` simulaciones conservando los mismos tamaños de grupo, el máximo obtenido es `3/17` coincidencias, nunca `≥4`, y bajo un modelo nulo empírico de líderes de cuatro cifras la relación supera la corrección de Bonferroni sobre `53.17M` comparaciones con `p ≤ 6.40 × 10⁻¹³` para `k=10` líderes / `≤ 5.78 × 10⁻¹⁵` para `k=11`.)
- **4 grupos con diferencia de `±1` asociados directamente a nudos compuestos físicos `L+E(1)`:**
  - `G14`: `3095` frente a `3096` — tanto en `KH0502 #69` (`CORD_ID 3053740`) como en `KH0514 #45` (`3055888`), el valor `3096` está anudado físicamente como `3095` (`Sx3 + Sx9 + L(5)`) más un nudo en forma de ocho `E(1)` separado debajo.
  - `G18`: `2115` (con `L(5)+E(1)` en `#159`, `3056410`) frente a `KH0502 #86` (`3053757`) = `2114` — y `KH0502 #86` lleva una cuerda subsidiaria `YB` (`3053821`) de **`94`**, lo que concilia exactamente `KH0514 #66` (`2020 + 94 = 2114`).
  - `G20`: `2105` (dos nudos `L+E(1)` en `#176` y `#177`) frente a `2106`.
  - `G22`: `1654` (`L(7)+E(1)` en `#180`, `3056431`) frente a `1653` tanto en `KH0502 #101` como en `KH0514 #82`.
- **4 faltantes explicados por roturas registradas o notas `untied`:** `G5` (`3293` vs. `3317`, `−24`: `#45` rota a `6.5 cm` debajo de `300`), `G9` (`3243` vs. `3249`, `−6`: `#77 = 340` con nota `untied`), `G11` (`2749` vs. `3320`, `−571`: fragmentos rotos `#95, #99` y `#93` `untied`) y `G16` (`1234` vs. `2275`, `−1041`: solo `6` cuerdas presentes con dos fragmentos sin nudos `#140, #141`).
- **2 desplazamientos exactos en la posición de centenas:** `G13` (`2533` vs. `2633`, `−100`) y `G19` (`1888` vs. `1588`, `+300`, grupo de 10 cuerdas).
- **Cierre contable de tres niveles mediante las cuerdas subsidiarias de `KH0514`:** Al incorporar las `13` cuerdas subsidiarias de segundo nivel de `KH0514`, sus grupos intactos cierran a la unidad exacta entre los totales brutos (coincidentes con `KH0517`) y las particiones de `KH0514` (incluyendo la deducción fija de `47` estudiada por Urton y Chu 2019): `KH0514` Grupo 3 (`= KH0517 G7`; `+11` en la subsidiaria `AB` `3055957` cierra `−11 → 0`) y Grupo 4 (`= KH0517 G8`; `+34` en la subsidiaria `D0` `3055958` cierra `−34 → 0`), sumándose a los Grupos `8, 10, 16` y `17` de `KH0514` que ya cierran en `0`. Por su parte, los pequeños saldos negativos restantes (`KH0514` Grupo `5: −10`, Grupo `6: −10`, Grupo `7: −44`, Grupo `12: −12` con subsidiaria `AB` de `+9`) coinciden precisamente con subsidiarias marrón oscuro (`KB`/`MB`) rotas (`3055959–3055962, 3055965`).

*(Por prudencia metodológica, señalamos que la identidad numérica demuestra cuentas compartidas entre los tres ejemplares, sin fijar por sí sola el orden cronológico de elaboración entre `UR278` y `UR266`/`UR275`. Asimismo, notamos que un cuarto ejemplar del mismo conjunto de la Unidad 20N —`KH0506` / `UR269` / `#13828`, UE 11— comparte `6` números exactos de cuatro cifras y deducciones de `46/47` fuera de secuencia.)*

Antes de preparar una versión pública, le agradecería mucho si pudiera orientarme sobre dos puntos:
1. ¿Había sido vinculado `UR278` (`#13833-2014`) con `UR266` y `UR275` en notas de excavación inéditas, tesis o análisis en curso de su proyecto?
2. En caso de que las fotografías o fichas de registro originales estén disponibles, ¿tendría alguna observación sobre los nudos compuestos `L+E(1)` o sobre las diferencias puntuales en `G13` (`−100`) y `G19` (`+300`)?

Las tablas completas de conciliación grupo por grupo y los scripts de verificación se encuentran en: [Link to live research essay / GitHub repo].

Le agradezco de antemano su tiempo y su valiosa labor en el estudio de Inkawasi.

Atentamente,  
Alim Maasoglu  
[Afiliación / Investigador independiente]  
[Correo electrónico]
