#!/bin/sh
# Lunar expert = gate + game-only recipe (256 random neurons, GA teacher), next to the CartPole expert.
cd "$(dirname "$0")/.."
for cfg in "16 2"; do   # "32 3" was started but not finished
  set -- $cfg
  HF_HUB_OFFLINE=1 caffeinate -ims $HOME/venvs/gym/bin/python moe/two_experts.py --neurons 256 --pcs $1 --beta $2 \
    --teacher lunarlander/ga_teacher.npz --rounds 12 --train-games 32 --eval-seed 9000 \
    --save moe/combo_pcs$1_b$2.npz 2>&1 | grep -v "Warning\|Loading weights" > moe/combo_pcs$1_b$2.log
done
