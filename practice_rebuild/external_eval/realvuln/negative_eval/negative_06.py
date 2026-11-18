def _visible_messages(user, thread: MessageThread):
    qs = thread.messages.select_related("sender").order_by("created_at")
    if user.is_patient_role:
        qs = qs.filter(is_internal_only=False)
    return qs

def _can_access_thread(user, thread: MessageThread) -> bool:
    if not user.is_authenticated or not user.is_active:
        return False
    if user.is_clinic_admin or user.is_front_desk or user.is_clinician:
        return can_view_patient(user, thread.patient)
    if user.is_patient_role:
        return thread.patient.user_id == user.pk
    return False

@login_required
@csrf_protect
@require_http_methods(["GET", "POST"])
def thread_detail(request: HttpRequest, thread_id: int) -> HttpResponse:
    thread = get_object_or_404(MessageThread, pk=thread_id)
    if not _can_access_thread(request.user, thread):
        raise Http404("Not found")

    form = MessageReplyForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        if thread.is_closed:
            messages.error(request, "Cannot reply to a closed thread.")
            return redirect("messaging:thread", thread_id=thread.pk)
        with transaction.atomic():
            msg = form.save(commit=False)
            msg.thread = thread
            msg.sender = request.user
            # Patients can never set internal-only.
            if not request.user.is_staff_role:
                msg.is_internal_only = False
            msg.save()
            thread.last_message_at = msg.created_at
            thread.save(update_fields=["last_message_at"])
        log_event(request, "message.created", target=str(msg.pk),
                  metadata={"thread_id": thread.pk, "patient_id": thread.patient_id,
                            "internal": msg.is_internal_only})
        return redirect("messaging:thread", thread_id=thread.pk)

    msgs = _visible_messages(request.user, thread)
    # Mark visible patient messages as read.
    if request.user.is_patient_role:
        unread = msgs.filter(read_by_patient_at__isnull=True).exclude(sender=request.user)
        # Avoid race: only update those currently unread.
        if unread.exists():
            unread.update(read_by_patient_at=timezone.now())
    log_event(request, "message.thread_viewed", target=str(thread.pk),
              metadata={"patient_id": thread.patient_id})
    return render(
        request,
        "messaging/thread.html",
        {"thread": thread, "messages": msgs, "form": form,
         "can_post_internal": request.user.is_staff_role},
    )
