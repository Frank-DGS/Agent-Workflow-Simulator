"""Build the offline PDF from report.md with Pandoc and the Python Typst binding."""
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile

import typst

HERE = Path(__file__).resolve().parent
source = (HERE / "report.md").read_text()
pages = [(HERE / "layout.typ").read_text()]
for number, section in enumerate(source.split("<!-- page -->"), 1):
    output = subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "typst", "--wrap=none", "--fail-if-warnings"],
        cwd=HERE, input=section, text=True, check=True, capture_output=True,
    ).stdout
    # Pandoc emits the images' nominal dimensions at a fixed pixel density.
    width = "119mm" if "errors.png" in output else "160mm"
    output = re.sub(r'#box\(width: [\d.]+pt, image\("([^"]+)"\)\)',
                    rf'#image("\1", width: {width})', output)
    if number > 1:
        pages.append("#pagebreak()")
    if number == 5:
        pages.append("#set text(size: 10.6pt)")
    if number == 6:
        pages.append("#set text(size: 11pt)")
    if number == 10:
        pages.append("#set text(size: 11.8pt)")
    if "参考文献" in section:
        pages.append("#set text(size: 10pt)\n#set par(leading: 0.54em, spacing: 0.65em)")
    pages.append(output.replace(" sect I", " ∩ I"))
with NamedTemporaryFile(suffix=".typ", dir=HERE, mode="w") as file:
    file.write("\n\n".join(pages))
    file.flush()
    typst.compile(file.name, root=HERE.parent, output=str(HERE / "report.pdf"))
