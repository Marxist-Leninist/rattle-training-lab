import pathlib,sys
root=pathlib.Path(__file__).resolve().parent
# Use the existing tokenizer, parser, expression and statement lowering as-is.
# Delete only the previous one-function ABI constraint (not source or math).
s=(root/'lower_head.py').read_text()
a=s.index("        sig=(True,[('slice'")
b=s.index("        return ",a)
compiled=s[:a]+s[b:s.index("if __name__=='__main__':")]
ns={'__name__':'head_stage_lower'}
exec(compile(compiled,'existing_head_lowering','exec'),ns)
comp=ns['Compiler']((root/'stages.rt').read_text());out=comp.lower()
expected={'logit','row_peak','row_exp','row_norm','g_weight','g_hidden','stats'}
actual={k[4:] for k,(pub,_,_) in comp.functions.items() if pub}
assert actual==expected, (actual,expected)
(root/'translated_stages.inc').write_text(out)
