import uuid

def get_visitor_id(request):
    if "visitor_id" not in request.session:
        request.session["visitor_id"] = str(uuid.uuid4())
    return request.session["visitor_id"]
