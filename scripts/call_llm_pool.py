#!/usr/bin/env python3
"""Bounded provider routing with per-run call and output-token reservations."""
import json,os,sys,urllib.error,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def load_providers(path=None):
 return json.loads(Path(path or ROOT/"config/providers.json").read_text(encoding="utf-8"))

class RunBudget:
 """Conservative budget: reserve each request's full output cap before sending it."""
 def __init__(self,policy=None):
  policy=policy or json.loads((ROOT/"config"/"policy.json").read_text(encoding="utf-8"))
  limits=policy.get("budgets",{})
  self.max_calls=int(limits.get("max_calls_per_run",3))
  self.max_input_chars=int(limits.get("max_input_chars_per_call",16000))
  self.max_output_tokens_per_call=int(limits.get("max_output_tokens_per_call",6000))
  self.max_total_output_tokens=int(limits.get("max_total_output_tokens_per_run",9000))
  if min(self.max_calls,self.max_input_chars,self.max_output_tokens_per_call,self.max_total_output_tokens)<1:
   raise ValueError("LLM budget limits must all be at least 1")
  self.calls=0
  self.reserved_output_tokens=0

 def reserve(self,requested_tokens):
  if self.calls>=self.max_calls:
   raise RuntimeError("LLM run call budget exhausted")
  remaining=self.max_total_output_tokens-self.reserved_output_tokens
  if remaining<1:
   raise RuntimeError("LLM run output-token budget exhausted")
  granted=min(int(requested_tokens),self.max_output_tokens_per_call,remaining)
  if granted<1:
   raise RuntimeError("LLM per-call output-token budget exhausted")
  self.calls+=1
  self.reserved_output_tokens+=granted
  return granted

def _post_json(url,payload,headers,timeout):
 req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers=headers,method="POST")
 with urllib.request.urlopen(req,timeout=timeout) as r:return json.loads(r.read().decode("utf-8"))

def call_provider(name,cfg,stage,system,user):
 key=os.getenv(cfg.get("api_key_env",""),"").strip()
 if not key:raise RuntimeError("missing configured provider credential")
 model=os.getenv(cfg.get("model_env",""),"").strip() if cfg.get("model_env") else ""
 model=model or cfg.get("default_model","").strip()
 if not model:raise RuntimeError("missing configured provider model")
 timeout=min(int(stage.get("timeout_seconds",45)),60)
 max_tokens=int(stage.get("max_output_tokens",1200))
 if cfg.get("type")=="gemini":
  url=f'{cfg["base_url"].rstrip("/")}/{model}:generateContent'
  data=_post_json(url,{"contents":[{"role":"user","parts":[{"text":system+"\n\n"+user}]}],"generationConfig":{"temperature":float(stage.get("temperature",.1)),"maxOutputTokens":max_tokens}},{"Content-Type":"application/json","x-goog-api-key":key},timeout)
  return data["candidates"][0]["content"]["parts"][0]["text"]
 if cfg.get("type")=="openai_compatible":
  url=cfg["base_url"]
  data=_post_json(url,{"model":model,"messages":[{"role":"system","content":system},{"role":"user","content":user}],"temperature":float(stage.get("temperature",.1)),"max_tokens":max_tokens},{"Content-Type":"application/json","Authorization":"Bearer "+key},timeout)
  return data["choices"][0]["message"]["content"]
 raise RuntimeError("unsupported configured provider type")

def call_llm(stage_name,system_prompt,user_prompt,preferred="auto",config_path=None,budget=None):
 cfg=load_providers(config_path);stage=cfg.get("stages",{}).get(stage_name)
 if not stage:raise ValueError("Unknown LLM stage: "+stage_name)
 max_chars=int(stage.get("max_input_chars",12000))
 if budget:
  max_chars=min(max_chars,budget.max_input_chars)
 system_prompt=system_prompt[:max_chars//3]
 user_prompt=user_prompt[:max_chars-len(system_prompt)]
 providers=cfg.get("providers",{})
 if preferred!="auto":
  order=[preferred]
 else:
  order=list(stage.get("preferred_order",cfg.get("default_order",[])))
  order.extend(stage.get("fallback_order",[]))
 if not order:raise RuntimeError("No provider configured for stage")
 errors=[]
 for name in order:
  item=providers.get(name)
  if not item or item.get("enabled",True) is not True:continue
  request_stage=dict(stage)
  if budget:
   request_stage["max_output_tokens"]=budget.reserve(int(stage.get("max_output_tokens",1200)))
  try:return call_provider(name,item,request_stage,system_prompt,user_prompt)
  except urllib.error.HTTPError as e:
   errors.append(f"{name}:HTTP_{e.code}")
   if e.code not in cfg.get("retry_on_status",[429,500,502,503,504]):break
  except Exception as e:
   errors.append(f"{name}:{type(e).__name__}")
 raise RuntimeError("Configured provider unavailable or disabled: "+(",".join(errors) or "no enabled provider in stage order"))

if __name__=="__main__":
 if len(sys.argv)<4:raise SystemExit(2)
 print(call_llm(sys.argv[1],Path(sys.argv[2]).read_text(),Path(sys.argv[3]).read_text(),sys.argv[4] if len(sys.argv)>4 else "auto"))
