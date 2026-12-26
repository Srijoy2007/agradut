#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
decomposePar -force > log.decompose 2>&1
mpirun -np @cores@ potentialFoam -parallel > log.potential 2>&1
mpirun -np @cores@ simpleFoam -parallel > log.simple 2>&1
reconstructPar -latestTime > log.reconstruct 2>&1
rm -rf processor*
