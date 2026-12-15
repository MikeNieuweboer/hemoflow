#!/bin/bash
#SBATCH -J Hemoflow
#SBATCH -t 1:00:00
#SBATCH -n 32 # Number of needed processors
#SBATCH -p rome #partition allocation
#SBATCH --mail-type=BEGIN,END
#SBATCH --mail-user=nieuweboermike@gmail.com

BASE_DIR="$HOME/hemoflow"
EXE="build/hemoFlow"
RANK_COUNT=32

cd $BASE_DIR

echo "Setting up Snellius environment"
source scripts/snellius_env.sh

echo "Running Hemoflow with:"
echo "Rank count: $RANK_COUNT"
echo "Config: $SLURM_SUBMIT_DIR/$1"

echo "Running..."
time mpirun -n $RANK_COUNT $EXE "$SLURM_SUBMIT_DIR/$1"
