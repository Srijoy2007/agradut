#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
surfaceFeatureExtract > log.features 2>&1
blockMesh > log.blockMesh 2>&1
decomposePar -force > log.decompose 2>&1
mpirun -np @cores@ snappyHexMesh -parallel -overwrite > log.snappy 2>&1
reconstructParMesh -constant > log.reconstruct 2>&1
rm -rf processor*
checkMesh > log.checkMesh 2>&1
