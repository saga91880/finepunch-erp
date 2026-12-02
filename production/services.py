from django.db import transaction

from .models import JobCard, JobEvent


@transaction.atomic
def advance(job: JobCard, user=None, note=""):
    if job.is_ready:
        return job
    JobEvent.objects.create(job=job, stage=job.stage, action=JobEvent.ADVANCE, user=user,
                            note=note or (f"on {job.machine}" if job.machine else ""))
    job.step += 1
    job.machine = None
    job.save(update_fields=["step", "machine"])
    return job


@transaction.atomic
def move_back(job: JobCard, user=None, note=""):
    if job.step == 0:
        return job
    job.step -= 1
    job.save(update_fields=["step"])
    JobEvent.objects.create(job=job, stage=job.stage, action=JobEvent.BACK, user=user, note=note)
    return job


@transaction.atomic
def qc_reject(job: JobCard, user=None, note=""):
    """Send a job back one stage for rework and count the rejection."""
    if job.stage != "qc":
        raise ValueError("Only jobs at QC can be rejected.")
    JobEvent.objects.create(job=job, stage="qc", action=JobEvent.REJECT, user=user, note=note)
    job.qc_rejects += 1
    job.step = max(0, job.step - 1)
    job.save(update_fields=["qc_rejects", "step"])
    return job


def assign_machine(job: JobCard, machine, user=None):
    job.machine = machine
    job.save(update_fields=["machine"])
    JobEvent.objects.create(job=job, stage=job.stage, action=JobEvent.ASSIGN, user=user,
                            note=str(machine) if machine else "unassigned")
