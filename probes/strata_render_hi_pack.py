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

def raise_exception(message):
    raise ValueError(message)

def tojson(x, ensure_ascii=False, indent=None, separators=None, sort_keys=False):
    return json.dumps(x, ensure_ascii=ensure_ascii, indent=indent, separators=separators, sort_keys=sort_keys)

env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                    extensions=["jinja2.ext.loopcontrols", _GenerationExtension])
env.filters["tojson"] = tojson
env.globals["raise_exception"] = raise_exception
template = env.from_string(path.read_text(encoding="utf-8"))

messages = [{"role": "user", "content": "hi"}]
for kwargs in [{"reasoning_effort": "high"}, {}, {"enable_thinking": False}, {"reasoning_effort": "xhigh"}]:
    out = template.render(messages=messages, tools=None, add_generation_prompt=True, **kwargs)
    print("KW", kwargs)
    print(repr(out))
    print("---")
