#!/bin/bash

#SBATCH --partition cpu
#SBATCH --time 1-00:00:00
#SBATCH --job-name indep_pm
#SBATCH --output job-%J.out
#SBATCH --mail-user=shouei@post.bgu.ac.il
#SBATCH --mail-type=ALL
#SBATCH --mem=16G
#SBATCH --cpus-per-task=8

echo $(date)
echo -e "\nSLURM_JOBID:\t\t" $SLURM_JOBID
echo -e "SLURM_JOB_NODELIST:\t" $SLURM_JOB_NODELIST "\n\n"

/home/shouei/.conda/envs/knesset_face_gpu/bin/python \
    /home/shouei/independence_day_pm/run.py "$1"
