def _can_view(user, doc: HRDocument) -> bool:
    """Server-side visibility decision for an HRDocument.

    Rules (defense in depth — also enforced by the queryset filters used in
    list views):
      * superuser & hr_admin: always.
      * payroll_specialist: only PAYSLIP / TAX_FORM categories.
      * manager: only when the doc is on a direct report AND the doc's
        visibility mode is "manager_visible" AND the doc is not HR-internal.
      * employee: only their own documents, AND only if visible_to_employee.
    """
    if user.is_superuser or user.role == "hr_admin":
        return True

    if user.role == "payroll_specialist":
        return doc.category in {DocumentCategory.PAYSLIP, DocumentCategory.TAX_FORM}

    if user.role == "manager":
        if doc.employee.manager_id != user.id:
            return False
        if not doc.visible_to_employee:
            return False
        return doc.visibility_mode() == "manager_visible"

    if doc.employee.user_id != user.id:
        return False
    return doc.visible_to_employee

@any_role_required
def document_download(request, doc_id: int):
    doc = get_object_or_404(HRDocument, pk=doc_id)
    if not _can_view(request.user, doc):
        raise PermissionDenied("You do not have access to this document.")
    audit_record(
        actor=request.user,
        action="document_downloaded",
        target_type="document",
        target_id=doc.id,
        target_label=doc.title[:255],
        request=request,
    )
    return guarded_file_response(
        field_file=doc.file,
        display_filename=doc.original_filename or doc.title,
        content_type=doc.content_type or "application/octet-stream",
    )
