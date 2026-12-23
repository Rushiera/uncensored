import json
from pathlib import Path
import jinja2
import jinja2.ext
from jinja2.sandbox import ImmutableSandboxedEnvironment

path = Path(r"D:\Mau\WorkSpace\uncensored\Strata-data\packs\qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated\tokenizer\chat_template.jinja")

class _GenerationExtension(jinja2.ext.Extension):
    tags = {"generation"}
    def parse(self, parser):
        next(parser.stream)
        return parser.parse_statements(("name:endgeneration",), drop_needle=True)

env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                    extensions=["jinja2.ext.loopcontrols", _GenerationExtension])
env.globals["raise_exception"] = lambda m: (_ for _ in ()).throw(ValueError(m))
env.filters["tojson"] = lambda x, **k: json.dumps(x, ensure_ascii=False)
tpl = env.from_string(path.read_text(encoding="utf-8"))
out = tpl.render(messages=[{"role": "user", "content": "hi"}], tools=None, add_generation_prompt=True, reasoning_effort="high")
print("len chars:", len(out))
print("tail repr:", repr(out[-60:]))
print("chars tail:", [hex(ord(c)) for c in out[-16:]])
