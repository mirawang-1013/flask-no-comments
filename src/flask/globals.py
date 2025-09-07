"""Flask global objects and context variables.

This module defines the global objects that are available in Flask applications,
such as 'request', 'session', 'g', and 'current_app'. These are implemented
as context-local proxies that automatically resolve to the correct object
for the current request or application context.
"""
from __future__ import annotations



import typing as t

from contextvars import ContextVar



from werkzeug.local import LocalProxy



if t.TYPE_CHECKING:                    

    from .app import Flask

    from .ctx import _AppCtxGlobals

    from .ctx import AppContext

    from .ctx import RequestContext

    from .sessions import SessionMixin

    from .wrappers import Request





_no_app_msg = """\
Working outside of application context.

This typically means that you attempted to use functionality that needed
the current application. To solve this, set up an application context
with app.app_context(). See the documentation for more information.\
"""

_cv_app: ContextVar[AppContext] = ContextVar("flask.app_ctx")

#: The current application context. Use this to access the current app.
app_ctx: AppContext = LocalProxy(                            

    _cv_app, unbound_message=_no_app_msg

)

#: The current Flask application instance.
current_app: Flask = LocalProxy(                            

    _cv_app, "app", unbound_message=_no_app_msg

)

#: Application context global object for storing data during a request.
g: _AppCtxGlobals = LocalProxy(                            

    _cv_app, "g", unbound_message=_no_app_msg

)



_no_req_msg = """\
Working outside of request context.

This typically means that you attempted to use functionality that needed
an active HTTP request. Consult the documentation on testing for
information about how to avoid this problem.\
"""

_cv_request: ContextVar[RequestContext] = ContextVar("flask.request_ctx")

#: The current request context.
request_ctx: RequestContext = LocalProxy(                            

    _cv_request, unbound_message=_no_req_msg

)

#: The current request object containing HTTP request data.
request: Request = LocalProxy(                            

    _cv_request, "request", unbound_message=_no_req_msg

)

#: The current session object for storing user data across requests.
session: SessionMixin = LocalProxy(                            

    _cv_request, "session", unbound_message=_no_req_msg

)

