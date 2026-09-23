#!/bin/zsh

rm entry.zip
rm -r examples/**/__pycache__

cd ..

setopt extendedglob


zip -r emllang/entry.zip emllang/*.cpp emllang/emllang.py emllang/*.markdown emllang/ci.sh emllang/examples/*~emllang/examples/pi1000