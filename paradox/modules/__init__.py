from . import (afterlife, assumptions, collision, disaster, extinction, future, impact, intent, memory, mutate, parallel,
               reality, recover, restore, security, tokens)

# CLI name -> module. Feature numbers follow the spec (01 FeatureAfterlife ... 16 TokenZero).
REGISTRY = {"afterlife": afterlife, "parallel": parallel, "future": future, "reality": reality, "impact": impact,
            "collision": collision, "restore": restore, "disaster": disaster, "extinction": extinction, "intent": intent,
            "security": security, "recover": recover, "assumptions": assumptions, "mutate": mutate, "memory": memory,
            "tokens": tokens}
# Static, side-effect-free capabilities run by `paradox full`.
FULL = ["recover", "reality", "security", "assumptions", "future", "collision", "extinction", "intent"]
