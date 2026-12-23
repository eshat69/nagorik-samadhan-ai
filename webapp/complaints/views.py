# # from django.shortcuts import render

# # Create your views here.


# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib.auth.decorators import login_required
# from django.contrib import messages

# from .forms import ComplaintForm
# from .models import Complaint


# @login_required
# def submit_complaint(request):

#     if request.method == 'POST':
#         form = ComplaintForm(request.POST)

#         if form.is_valid():
#             complaint = form.save(commit=False)
#             complaint.user = request.user
#             complaint.save()

#             messages.success(
#                 request,
#                 'আপনার অভিযোগ সফলভাবে জমা হয়েছে!'
#             )

#             return redirect(
#                 'complaint_detail',
#                 tracking_id=complaint.tracking_id
#             )

#     else:
#         form = ComplaintForm()

#     return render(
#         request,
#         'complaints/submit.html',
#         {'form': form}
#     )


# @login_required
# def my_complaints(request):

#     complaints = Complaint.objects.filter(
#         user=request.user
#     ).order_by('-created_at')

#     return render(
#         request,
#         'complaints/my_complaints.html',
#         {'complaints': complaints}
#     )


# @login_required
# def complaint_detail(request, tracking_id):

#     complaint = get_object_or_404(
#         Complaint,
#         tracking_id=tracking_id,
#         user=request.user
#     )

#     return render(
#         request,
#         'complaints/detail.html',
#         {'complaint': complaint}
#     )
# ==========================================


import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .forms import ComplaintForm
from .models import Complaint

from ml_engine.services.predictor import analyze_complaint


logger = logging.getLogger(__name__)


@login_required
def submit_complaint(request):

    if request.method == 'POST':
        form = ComplaintForm(request.POST)

        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.user = request.user

            # Save complaint first, even if AI analysis fails.
            complaint.save()

            try:
                result = analyze_complaint(complaint.description)

                complaint.predicted_category = (
                    result.get('predicted_category') or ''
                )

                complaint.suggested_severity = (
                    result.get('suggested_severity') or ''
                )

                complaint.recommended_department = (
                    result.get('recommended_department') or ''
                )

                complaint.potential_duplicate = (
                    result.get('potential_duplicate', False)
                )

                complaint.duplicate_similarity = (
                    result.get('duplicate_similarity')
                )

                complaint.duplicate_status = (
                    result.get('duplicate_status') or ''
                )

                # Store JSON-safe similarity information.
                complaint.similar_complaints = [
                    {
                        'complaint_id': int(row['complaint_id']),
                        'category': str(row.get('category', '')),
                        'cleaned_text': str(row.get('cleaned_text', '')),
                        'similarity_score': float(
                            row.get('similarity_score', 0)
                        ),
                        'similarity_percentage': float(
                            row.get('similarity_percentage', 0)
                        ),
                    }
                    for row in result.get('similar_complaints', [])
                ]

                complaint.save()

                messages.success(
                    request,
                    'অভিযোগ সফলভাবে জমা হয়েছে এবং AI বিশ্লেষণ সম্পন্ন হয়েছে!'
                )

            except Exception:
                logger.exception(
                    "ML analysis failed for complaint %s",
                    complaint.tracking_id
                )

                messages.warning(
                    request,
                    'অভিযোগ জমা হয়েছে, তবে AI বিশ্লেষণ সম্পন্ন করা যায়নি।'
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


# @login_required
# def complaint_detail(request, tracking_id):

#     complaint = get_object_or_404(
#         Complaint,
#         tracking_id=tracking_id,
#         user=request.user
#     )

#     return render(
#         request,
#         'complaints/detail.html',
#         {'complaint': complaint}
#     )
@login_required
def track_complaint(request):
    from uuid import UUID

    error = None

    if request.method == 'POST':
        tracking_id = request.POST.get('tracking_id', '').strip()

        try:
            tracking_id = UUID(tracking_id)

            complaint = Complaint.objects.filter(
                tracking_id=tracking_id,
                user=request.user
            ).first()

            if complaint:
                return redirect(
                    'complaint_detail',
                    tracking_id=complaint.tracking_id
                )

            error = 'অভিযোগটি খুঁজে পাওয়া যায়নি।'

        except ValueError:
            error = 'সঠিক Tracking ID প্রদান করুন।'

    return render(
        request,
        'complaints/track.html',
        {'error': error}
    )