#!/bin/bash
# Get llama.cpp at the version the duck was built on, add the duck patch and compile it. pond.sh runs this for you.
# Safe to run again if it gets cut off.
set -e
cd "$(dirname "$0")"
REV=7b923e60af99239b876f33c192b736623ab573cf
for t in git cmake c++; do command -v $t >/dev/null || { echo "Missing: $t. Install Apple's tools with 'xcode-select --install' and cmake with 'brew install cmake', then run this again."; exit 1; }; done
[ -d llama.cpp/.git ] || git init -q llama.cpp
if ! git -C llama.cpp rev-parse -q --verify HEAD >/dev/null; then
  echo "Getting llama.cpp..."
  git -C llama.cpp fetch -q --depth 1 https://github.com/ggml-org/llama.cpp "$REV"
  git -C llama.cpp checkout -q FETCH_HEAD
fi
grep -q 'struct duck_urge' llama.cpp/common/sampling.cpp || git -C llama.cpp apply ../engine/duck.patch
echo "Compiling the engine (a few minutes)..."
cmake -S llama.cpp -B llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_BUILD_MTMD=OFF >llama.cpp/build.log 2>&1 &&
cmake --build llama.cpp/build --target llama-server llama-cli llama-cvector-generator -j 8 >>llama.cpp/build.log 2>&1 ||
  { echo "Compiling failed. The end of llama.cpp/build.log:"; tail -15 llama.cpp/build.log; exit 1; }
echo "Engine ready."
