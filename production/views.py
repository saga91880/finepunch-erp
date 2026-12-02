from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from masters.models import STAGES, Machine

from . import services
from .models import JobCard


@login_required
def board(request):
    jobs = (JobCard.objects.filter(order_item__order__invoice__isnull=True)
            .select_related("order_item__order__customer", "machine"))
    machines = list(Machine.objects.filter(active=True))
    columns = [{"code": code, "label": label, "jobs": [],
                "machines": [m for m in machines if m.stage == code]} for code, label in STAGES]
    columns.append({"code": "ready", "label": "Ready to dispatch", "jobs": [], "machines": []})
    by_code = {c["code"]: c for c in columns}
    for job in jobs:
        by_code[job.stage]["jobs"].append(job)
    return render(request, "production/board.html", {"columns": columns})


@login_required
def job_detail(request, pk):
    job = get_object_or_404(JobCard.objects.select_related("order_item__order__customer"), pk=pk)
    return render(request, "production/job_detail.html", {"job": job, "events": job.events.select_related("user")})


@login_required
@require_POST
def job_action(request, pk, action):
    job = get_object_or_404(JobCard, pk=pk)
    note = request.POST.get("note", "")[:200]
    if action == "advance":
        services.advance(job, request.user, note)
    elif action == "back":
        services.move_back(job, request.user, note)
    elif action == "reject":
        try:
            services.qc_reject(job, request.user, note)
            messages.warning(request, f"{job.number} rejected at QC and sent back to {job.stage_label}.")
        except ValueError as e:
            messages.error(request, str(e))
    elif action == "assign":
        machine = Machine.objects.filter(pk=request.POST.get("machine") or None).first()
        services.assign_machine(job, machine, request.user)
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect("board")
