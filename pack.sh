#!/bin/zsh

rm entry.zip
rm -r examples/**/__pycache__

#cd ..

setopt extendedglob

zip -r entry.zip *.cpp emllang.py *.markdown ci.sh examples/*~examples/pi1000