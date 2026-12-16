"""Build the offline PDF from report.md with Pandoc and the Python Typst binding."""
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile

import typst

HERE = Path(__file__).resolve().parent
source = (HERE / "report.md").read_text(encoding="utf-8")
pages = [(HERE / "layout.typ").read_text(encoding="utf-8")]
for section in source.split("<!-- page -->"):
    output = subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "typst", "--wrap=none", "--fail-if-warnings"],
        cwd=HERE, input=section, text=True, check=True, capture_output=True,
    ).stdout
    # Keep the title's semantic content in the Markdown source.
    if output.startswith("= "):
        output = output.replace("工作流的排队网络", "工作流的\\ 排队网络", 1)
    output = re.sub(r"^#strong\[(?:摘要|关键词)\].*$", r"#abstract-line[\g<0>]", output, flags=re.M)
    output = re.sub(r"^(\\\[\d+\\\]) (.*)$", r"#reference([\1], [\2])", output, flags=re.M)
    # The square E1 heat map shares its page with the validation text.
    width = "104mm" if "errors.png" in output else "100%"
    output = re.sub(r'#box\(width: [\d.]+pt, image\("([^"]+)"\)\)',
                    rf'#image("\1", width: {width})', output)
    if "#table(" in output:
        output = output.replace("inset: 6pt", "inset: (x: 5pt, y: 4pt)")
        output = output.replace("\n)]\n, caption:", "\n  table.hline(stroke: 1pt),\n)],\n  kind: table, caption:")
    if len(pages) > 1:
        pages.append("#pagebreak()")
    pages.append(output.replace(" sect I", " ∩ I"))
with NamedTemporaryFile(suffix=".typ", dir=HERE, mode="w", encoding="utf-8") as file:
    file.write("\n\n".join(pages))
    file.flush()
    typst.compile(file.name, root=HERE.parent, output=str(HERE / "report.pdf"))
