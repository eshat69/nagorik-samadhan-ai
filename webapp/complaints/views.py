# from django.shortcuts import render

# Create your views here.


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .forms import ComplaintForm
from .models import Complaint


@login_required
def submit_complaint(request):

    if request.method == 'POST':
        form = ComplaintForm(request.POST)

        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.user = request.user
            complaint.save()

            messages.success(
                request,
                'আপনার অভিযোগ সফলভাবে জমা হয়েছে!'
            )

            return redirect(
                'complaint_detail',
                tracking_id=complaint.tracking_id
            )

    else:
        form = ComplaintForm()

    return render(
        request,
        'complaints/submit.html',
        {'form': form}
    )


@login_required
def my_complaints(request):

    complaints = Complaint.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(
        request,
        'complaints/my_complaints.html',
        {'complaints': complaints}
    )


@login_required
def complaint_detail(request, tracking_id):

    complaint = get_object_or_404(
        Complaint,
        tracking_id=tracking_id,
        user=request.user
    )

    return render(
        request,
        'complaints/detail.html',
        {'complaint': complaint}
    )
