"""Flask web application framework.

This module contains the main Flask application class and related functionality
for creating WSGI web applications.
"""
from __future__ import annotations



import collections.abc as cabc

import os

import sys

import typing as t

import weakref

from datetime import timedelta

from inspect import iscoroutinefunction

from itertools import chain

from types import TracebackType

from urllib.parse import quote as _url_quote



import click

from werkzeug.datastructures import Headers

from werkzeug.datastructures import ImmutableDict

from werkzeug.exceptions import BadRequestKeyError

from werkzeug.exceptions import HTTPException

from werkzeug.exceptions import InternalServerError

from werkzeug.routing import BuildError

from werkzeug.routing import MapAdapter

from werkzeug.routing import RequestRedirect

from werkzeug.routing import RoutingException

from werkzeug.routing import Rule

from werkzeug.serving import is_running_from_reloader

from werkzeug.wrappers import Response as BaseResponse

from werkzeug.wsgi import get_host



from . import cli

from . import typing as ft

from .ctx import AppContext

from .ctx import RequestContext

from .globals import _cv_app

from .globals import _cv_request

from .globals import current_app

from .globals import g

from .globals import request

from .globals import request_ctx

from .globals import session

from .helpers import get_debug_flag

from .helpers import get_flashed_messages

from .helpers import get_load_dotenv

from .helpers import send_from_directory

from .sansio.app import App

from .sansio.scaffold import _sentinel

from .sessions import SecureCookieSessionInterface

from .sessions import SessionInterface

from .signals import appcontext_tearing_down

from .signals import got_request_exception

from .signals import request_finished

from .signals import request_started

from .signals import request_tearing_down

from .templating import Environment

from .wrappers import Request

from .wrappers import Response



if t.TYPE_CHECKING:                    

    from _typeshed.wsgi import StartResponse

    from _typeshed.wsgi import WSGIEnvironment



    from .testing import FlaskClient

    from .testing import FlaskCliRunner

    from .typing import HeadersValue



T_shell_context_processor = t.TypeVar(

    "T_shell_context_processor", bound=ft.ShellContextProcessorCallable

)

T_teardown = t.TypeVar("T_teardown", bound=ft.TeardownCallable)

T_template_filter = t.TypeVar("T_template_filter", bound=ft.TemplateFilterCallable)

T_template_global = t.TypeVar("T_template_global", bound=ft.TemplateGlobalCallable)

T_template_test = t.TypeVar("T_template_test", bound=ft.TemplateTestCallable)





def _make_timedelta(value: timedelta | int | None) -> timedelta | None:
    """Convert an integer or timedelta to a timedelta object.
    
    Args:
        value: Integer seconds or timedelta object, or None.
        
    Returns:
        A timedelta object or None if input was None.
    """
    if value is None or isinstance(value, timedelta):

        return value



    return timedelta(seconds=value)





class Flask(App):
    """The Flask application object.
    
    This is the central object that implements a WSGI application and acts as
    the central registry for view functions, URL rules, template configuration,
    and much more.
    
    Usually you create a Flask instance in your main module or in the __init__.py
    file of your package like this::
    
        from flask import Flask
        app = Flask(__name__)
    
    Attributes:
        default_config: Default configuration values for Flask applications.
        request_class: The class to use for request objects.
        response_class: The class to use for response objects.
        session_interface: The session interface to use for handling sessions.
    """



    default_config = ImmutableDict(

        {

            "DEBUG": None,

            "TESTING": False,

            "PROPAGATE_EXCEPTIONS": None,

            "SECRET_KEY": None,

            "SECRET_KEY_FALLBACKS": None,

            "PERMANENT_SESSION_LIFETIME": timedelta(days=31),

            "USE_X_SENDFILE": False,

            "TRUSTED_HOSTS": None,

            "SERVER_NAME": None,

            "APPLICATION_ROOT": "/",

            "SESSION_COOKIE_NAME": "session",

            "SESSION_COOKIE_DOMAIN": None,

            "SESSION_COOKIE_PATH": None,

            "SESSION_COOKIE_HTTPONLY": True,

            "SESSION_COOKIE_SECURE": False,

            "SESSION_COOKIE_PARTITIONED": False,

            "SESSION_COOKIE_SAMESITE": None,

            "SESSION_REFRESH_EACH_REQUEST": True,

            "MAX_CONTENT_LENGTH": None,

            "MAX_FORM_MEMORY_SIZE": 500_000,

            "MAX_FORM_PARTS": 1_000,

            "SEND_FILE_MAX_AGE_DEFAULT": None,

            "TRAP_BAD_REQUEST_ERRORS": None,

            "TRAP_HTTP_EXCEPTIONS": False,

            "EXPLAIN_TEMPLATE_LOADING": False,

            "PREFERRED_URL_SCHEME": "http",

            "TEMPLATES_AUTO_RELOAD": None,

            "MAX_COOKIE_SIZE": 4093,

            "PROVIDE_AUTOMATIC_OPTIONS": True,

        }

    )



                                                                               

                            

    request_class: type[Request] = Request



                                                        

                                                     

    response_class: type[Response] = Response



                                                               

                                                                          

      

                            

    session_interface: SessionInterface = SecureCookieSessionInterface()



    def __init__(

        self,

        import_name: str,

        static_url_path: str | None = None,

        static_folder: str | os.PathLike[str] | None = "static",

        static_host: str | None = None,

        host_matching: bool = False,

        subdomain_matching: bool = False,

        template_folder: str | os.PathLike[str] | None = "templates",

        instance_path: str | None = None,

        instance_relative_config: bool = False,

        root_path: str | None = None,

    ):
        """Initialize a Flask application.
        
        Args:
            import_name: The name of the application package.
            static_url_path: URL path for static files.
            static_folder: Folder with static files.
            static_host: Host to use when adding static route.
            host_matching: Enable host matching for URL rules.
            subdomain_matching: Enable subdomain matching for URL rules.
            template_folder: Folder containing templates.
            instance_path: Path to instance folder.
            instance_relative_config: Make config paths relative to instance.
            root_path: Path to the root of the application.
        """

        super().__init__(

            import_name=import_name,

            static_url_path=static_url_path,

            static_folder=static_folder,

            static_host=static_host,

            host_matching=host_matching,

            subdomain_matching=subdomain_matching,

            template_folder=template_folder,

            instance_path=instance_path,

            instance_relative_config=instance_relative_config,

            root_path=root_path,

        )



                                                                        

                                                                        

                                                                       

                           

        self.cli = cli.AppGroup()



                                                                      

                                                 

        self.cli.name = self.name



                                                                             

                                                                   

                                                                   

                                                                               

                                                                             

        if self.has_static_folder:

            assert bool(static_host) == host_matching, (

                "Invalid static_host/host_matching combination"

            )

                                                                               

                                                

            self_ref = weakref.ref(self)

            self.add_url_rule(

                f"{self.static_url_path}/<path:filename>",

                endpoint="static",

                host=static_host,

                view_func=lambda **kw: self_ref().send_static_file(**kw),                             

            )



    def get_send_file_max_age(self, filename: str | None) -> int | None:
        """Get the max age for sending a file.
        
        Args:
            filename: The filename being sent.
            
        Returns:
            Max age in seconds, or None for no caching.
        """

        value = current_app.config["SEND_FILE_MAX_AGE_DEFAULT"]



        if value is None:

            return None



        if isinstance(value, timedelta):

            return int(value.total_seconds())



        return value                               



    def send_static_file(self, filename: str) -> Response:
        """Send a static file from the static folder.
        
        Args:
            filename: The filename relative to the static folder.
            
        Returns:
            A Response object with the file contents.
            
        Raises:
            RuntimeError: If no static folder is configured.
        """

        if not self.has_static_folder:

            raise RuntimeError("'static_folder' must be set to serve static_files.")



                                                                        

                                                      

        max_age = self.get_send_file_max_age(filename)

        return send_from_directory(

            t.cast(str, self.static_folder), filename, max_age=max_age

        )



    def open_resource(

        self, resource: str, mode: str = "rb", encoding: str | None = None

    ) -> t.IO[t.AnyStr]:
        """Open a resource file relative to the application root path.
        
        Args:
            resource: The name of the resource file.
            mode: The file mode (r, rt, rb).
            encoding: Text encoding for text mode.
            
        Returns:
            An opened file object.
            
        Raises:
            ValueError: If mode is not a valid read mode.
        """

        if mode not in {"r", "rt", "rb"}:

            raise ValueError("Resources can only be opened for reading.")



        path = os.path.join(self.root_path, resource)



        if mode == "rb":

            return open(path, mode)                   



        return open(path, mode, encoding=encoding)



    def open_instance_resource(
        self, resource: str, mode: str = "rb", encoding: str | None = "utf-8"
    ) -> t.IO[t.AnyStr]:
        """Open a resource file relative to the instance folder.
        
        Args:
            resource: The name of the resource file.
            mode: The file mode (r, rt, rb).
            encoding: Text encoding for text mode.
            
        Returns:
            An opened file object.
        """
        path = os.path.join(self.instance_path, resource)



        if "b" in mode:

            return open(path, mode)



        return open(path, mode, encoding=encoding)



    def create_jinja_environment(self) -> Environment:
        """Create the Jinja environment for template rendering.
        
        Returns:
            A configured Jinja Environment instance.
        """
        options = dict(self.jinja_options)



        if "autoescape" not in options:

            options["autoescape"] = self.select_jinja_autoescape



        if "auto_reload" not in options:

            auto_reload = self.config["TEMPLATES_AUTO_RELOAD"]



            if auto_reload is None:

                auto_reload = self.debug



            options["auto_reload"] = auto_reload



        rv = self.jinja_environment(self, **options)

        rv.globals.update(

            url_for=self.url_for,

            get_flashed_messages=get_flashed_messages,

            config=self.config,

                                                                

                                                                       

                                                          

            request=request,

            session=session,

            g=g,

        )

        rv.policies["json.dumps_function"] = self.json.dumps

        return rv



    def create_url_adapter(self, request: Request | None) -> MapAdapter | None:
        """Create a URL adapter for the given request.
        
        Args:
            request: The request object, or None for application context.
            
        Returns:
            A MapAdapter instance, or None if no adapter can be created.
        """
        if request is not None:

            if (trusted_hosts := self.config["TRUSTED_HOSTS"]) is not None:

                request.trusted_hosts = trusted_hosts



                                                                  

            request.host = get_host(request.environ, request.trusted_hosts)                   

            subdomain = None

            server_name = self.config["SERVER_NAME"]



            if self.url_map.host_matching:

                                                                            

                                                              

                server_name = None

            elif not self.subdomain_matching:

                                                                                

                                                                                

                                   

                subdomain = self.url_map.default_subdomain or ""



            return self.url_map.bind_to_environ(

                request.environ, server_name=server_name, subdomain=subdomain

            )



                                                                     

        if self.config["SERVER_NAME"] is not None:

            return self.url_map.bind(

                self.config["SERVER_NAME"],

                script_name=self.config["APPLICATION_ROOT"],

                url_scheme=self.config["PREFERRED_URL_SCHEME"],

            )



        return None



    def raise_routing_exception(self, request: Request) -> t.NoReturn:
        """Raise the routing exception for the given request.
        
        Args:
            request: The request object with routing exception.
            
        Raises:
            The routing exception from the request.
        """
        if (

            not self.debug

            or not isinstance(request.routing_exception, RequestRedirect)

            or request.routing_exception.code in {307, 308}

            or request.method in {"GET", "HEAD", "OPTIONS"}

        ):

            raise request.routing_exception                      



        from .debughelpers import FormDataRoutingRedirect



        raise FormDataRoutingRedirect(request)



    def update_template_context(self, context: dict[str, t.Any]) -> None:
        """Update the template context with context processors.
        
        Args:
            context: The template context dictionary to update.
        """
        names: t.Iterable[str | None] = (None,)



                                                               

        if request:

            names = chain(names, reversed(request.blueprints))



                                                                      

                                                       

        orig_ctx = context.copy()



        for name in names:

            if name in self.template_context_processors:

                for func in self.template_context_processors[name]:

                    context.update(self.ensure_sync(func)())



        context.update(orig_ctx)



    def make_shell_context(self) -> dict[str, t.Any]:
        """Create the shell context for interactive shell sessions.
        
        Returns:
            A dictionary containing objects available in the shell.
        """
        rv = {"app": self, "g": g}

        for processor in self.shell_context_processors:

            rv.update(processor())

        return rv



    def run(

        self,

        host: str | None = None,

        port: int | None = None,

        debug: bool | None = None,

        load_dotenv: bool = True,

        **options: t.Any,

    ) -> None:
        """Run the application on a local development server.
        
        Args:
            host: The hostname to listen on.
            port: The port of the webserver.
            debug: Enable or disable debug mode.
            load_dotenv: Load environment variables from .env files.
            **options: Additional options passed to the underlying server.
            
        Note:
            Do not use this in production. Use a proper WSGI server instead.
        """

                                                                     

                                          

        if os.environ.get("FLASK_RUN_FROM_CLI") == "true":

            if not is_running_from_reloader():

                click.secho(

                    " * Ignoring a call to 'app.run()' that would block"

                    " the current 'flask' CLI command.\n"

                    "   Only call 'app.run()' in an 'if __name__ =="

                    ' "__main__"\' guard.',

                    fg="red",

                )



            return



        if get_load_dotenv(load_dotenv):

            cli.load_dotenv()



                                                      

            if "FLASK_DEBUG" in os.environ:

                self.debug = get_debug_flag()



                                                            

        if debug is not None:

            self.debug = bool(debug)



        server_name = self.config.get("SERVER_NAME")

        sn_host = sn_port = None



        if server_name:

            sn_host, _, sn_port = server_name.partition(":")



        if not host:

            if sn_host:

                host = sn_host

            else:

                host = "127.0.0.1"



        if port or port == 0:

            port = int(port)

        elif sn_port:

            port = int(sn_port)

        else:

            port = 5000



        options.setdefault("use_reloader", self.debug)

        options.setdefault("use_debugger", self.debug)

        options.setdefault("threaded", True)



        cli.show_server_banner(self.debug, self.name)



        from werkzeug.serving import run_simple



        try:

            run_simple(t.cast(str, host), port, self, **options)

        finally:

                                                                           

                                                                           

                                                                        

            self._got_first_request = False



    def test_client(self, use_cookies: bool = True, **kwargs: t.Any) -> FlaskClient:
        """Create a test client for this application.
        
        Args:
            use_cookies: Whether to enable cookie support.
            **kwargs: Additional arguments passed to the test client.
            
        Returns:
            A FlaskClient instance for testing.
        """
        cls = self.test_client_class
        if cls is None:

            from .testing import FlaskClient as cls

        return cls(                

            self, self.response_class, use_cookies=use_cookies, **kwargs

        )



    def test_cli_runner(self, **kwargs: t.Any) -> FlaskCliRunner:
        """Create a CLI runner for testing CLI commands.
        
        Args:
            **kwargs: Additional arguments passed to the CLI runner.
            
        Returns:
            A FlaskCliRunner instance for testing CLI commands.
        """
        cls = self.test_cli_runner_class



        if cls is None:

            from .testing import FlaskCliRunner as cls



        return cls(self, **kwargs)                



    def handle_http_exception(
        self, e: HTTPException
    ) -> HTTPException | ft.ResponseReturnValue:
        """Handle an HTTP exception.
        
        Args:
            e: The HTTP exception to handle.
            
        Returns:
            The exception or a response from an error handler.
        """
        if e.code is None:

            return e



                                                                  

                                                                        

                                                 

        if isinstance(e, RoutingException):

            return e



        handler = self._find_error_handler(e, request.blueprints)

        if handler is None:

            return e

        return self.ensure_sync(handler)(e)                               



    def handle_user_exception(
        self, e: Exception
    ) -> HTTPException | ft.ResponseReturnValue:
        """Handle an exception raised by user code.
        
        Args:
            e: The exception to handle.
            
        Returns:
            An HTTP exception or response from an error handler.
        """
        if isinstance(e, BadRequestKeyError) and (

            self.debug or self.config["TRAP_BAD_REQUEST_ERRORS"]

        ):

            e.show_exception = True



        if isinstance(e, HTTPException) and not self.trap_http_exception(e):

            return self.handle_http_exception(e)



        handler = self._find_error_handler(e, request.blueprints)



        if handler is None:

            raise



        return self.ensure_sync(handler)(e)                               



    def handle_exception(self, e: Exception) -> Response:
        """Handle an exception that occurred during request processing.
        
        Args:
            e: The exception that occurred.
            
        Returns:
            A Response object for the error.
        """
        exc_info = sys.exc_info()

        got_request_exception.send(self, _async_wrapper=self.ensure_sync, exception=e)

        propagate = self.config["PROPAGATE_EXCEPTIONS"]



        if propagate is None:

            propagate = self.testing or self.debug



        if propagate:

                                                                    

                                            

            if exc_info[1] is e:

                raise



            raise e



        self.log_exception(exc_info)

        server_error: InternalServerError | ft.ResponseReturnValue

        server_error = InternalServerError(original_exception=e)

        handler = self._find_error_handler(server_error, request.blueprints)



        if handler is not None:

            server_error = self.ensure_sync(handler)(server_error)



        return self.finalize_request(server_error, from_error_handler=True)



    def log_exception(
        self,
        exc_info: (tuple[type, BaseException, TracebackType] | tuple[None, None, None]),
    ) -> None:
        """Log an exception that occurred during request processing.
        
        Args:
            exc_info: Exception information tuple from sys.exc_info().
        """
        self.logger.error(

            f"Exception on {request.path} [{request.method}]", exc_info=exc_info

        )



    def dispatch_request(self) -> ft.ResponseReturnValue:
        """Dispatch the request to the view function.
        
        Returns:
            The return value of the view function.
        """

        req = request_ctx.request

        if req.routing_exception is not None:

            self.raise_routing_exception(req)

        rule: Rule = req.url_rule                            

                                                              

                                                                   

        if (

            getattr(rule, "provide_automatic_options", False)

            and req.method == "OPTIONS"

        ):

            return self.make_default_options_response()

                                                             

        view_args: dict[str, t.Any] = req.view_args                            

        return self.ensure_sync(self.view_functions[rule.endpoint])(**view_args)                               



    def full_dispatch_request(self) -> Response:
        """Dispatch a request with full error handling.
        
        Returns:
            A Response object.
        """
        self._got_first_request = True



        try:

            request_started.send(self, _async_wrapper=self.ensure_sync)

            rv = self.preprocess_request()

            if rv is None:

                rv = self.dispatch_request()

        except Exception as e:

            rv = self.handle_user_exception(e)

        return self.finalize_request(rv)



    def finalize_request(
        self,
        rv: ft.ResponseReturnValue | HTTPException,
        from_error_handler: bool = False,
    ) -> Response:
        """Finalize the request by creating and processing the response.
        
        Args:
            rv: The return value from the view function or error handler.
            from_error_handler: Whether this is called from an error handler.
            
        Returns:
            A finalized Response object.
        """
        response = self.make_response(rv)

        try:

            response = self.process_response(response)

            request_finished.send(

                self, _async_wrapper=self.ensure_sync, response=response

            )

        except Exception:

            if not from_error_handler:

                raise

            self.logger.exception(

                "Request finalizing failed with an error while handling an error"

            )

        return response



    def make_default_options_response(self) -> Response:
        """Create a default OPTIONS response.
        
        Returns:
            A Response object with allowed methods in the Allow header.
        """
        adapter = request_ctx.url_adapter

        methods = adapter.allowed_methods()                            

        rv = self.response_class()

        rv.allow.update(methods)

        return rv



    def ensure_sync(self, func: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]:
        """Ensure a function is synchronous by wrapping async functions.
        
        Args:
            func: The function to ensure is synchronous.
            
        Returns:
            A synchronous version of the function.
        """
        if iscoroutinefunction(func):

            return self.async_to_sync(func)



        return func



    def async_to_sync(
        self, func: t.Callable[..., t.Coroutine[t.Any, t.Any, t.Any]]
    ) -> t.Callable[..., t.Any]:
        """Convert an async function to a synchronous one.
        
        Args:
            func: The async function to convert.
            
        Returns:
            A synchronous version of the function.
            
        Raises:
            RuntimeError: If asgiref is not installed.
        """
        try:

            from asgiref.sync import async_to_sync as asgiref_async_to_sync

        except ImportError:

            raise RuntimeError(

                "Install Flask with the 'async' extra in order to use async views."

            ) from None



        return asgiref_async_to_sync(func)



    def url_for(
        self,
        /,
        endpoint: str,
        *,
        _anchor: str | None = None,
        _method: str | None = None,
        _scheme: str | None = None,
        _external: bool | None = None,
        **values: t.Any,
    ) -> str:
        """Generate a URL for the given endpoint.
        
        Args:
            endpoint: The endpoint name.
            _anchor: URL anchor/fragment.
            _method: HTTP method for the URL.
            _scheme: URL scheme (http/https).
            _external: Whether to generate an external URL.
            **values: Variable arguments for the URL rule.
            
        Returns:
            The generated URL.
            
        Raises:
            RuntimeError: If unable to build URLs outside request context.
            ValueError: If _scheme is specified without _external=True.
        """
        req_ctx = _cv_request.get(None)



        if req_ctx is not None:

            url_adapter = req_ctx.url_adapter

            blueprint_name = req_ctx.request.blueprint



                                                                       

                                                                   

            if endpoint[:1] == ".":

                if blueprint_name is not None:

                    endpoint = f"{blueprint_name}{endpoint}"

                else:

                    endpoint = endpoint[1:]



                                                                  

                                                          

            if _external is None:

                _external = _scheme is not None

        else:

            app_ctx = _cv_app.get(None)



                                                                     

                                                                    

                                         

            if app_ctx is not None:

                url_adapter = app_ctx.url_adapter

            else:

                url_adapter = self.create_url_adapter(None)



            if url_adapter is None:

                raise RuntimeError(

                    "Unable to build URLs outside an active request"

                    " without 'SERVER_NAME' configured. Also configure"

                    " 'APPLICATION_ROOT' and 'PREFERRED_URL_SCHEME' as"

                    " needed."

                )



                                                                    

                                

            if _external is None:

                _external = True



                                                                      

                                            

        if _scheme is not None and not _external:

            raise ValueError("When specifying '_scheme', '_external' must be True.")



        self.inject_url_defaults(endpoint, values)



        try:

            rv = url_adapter.build(                            

                endpoint,

                values,

                method=_method,

                url_scheme=_scheme,

                force_external=_external,

            )

        except BuildError as error:

            values.update(

                _anchor=_anchor, _method=_method, _scheme=_scheme, _external=_external

            )

            return self.handle_url_build_error(error, endpoint, values)



        if _anchor is not None:

            _anchor = _url_quote(_anchor, safe="%!#$&'()*+,/:;=?@")

            rv = f"{rv}#{_anchor}"



        return rv



    def make_response(self, rv: ft.ResponseReturnValue) -> Response:
        """Convert the return value from a view function to a Response object.
        
        Args:
            rv: The return value from a view function.
            
        Returns:
            A Response object.
            
        Raises:
            TypeError: If the return value cannot be converted to a response.
        """



        status: int | None = None

        headers: HeadersValue | None = None



                              

        if isinstance(rv, tuple):

            len_rv = len(rv)



                                            

            if len_rv == 3:

                rv, status, headers = rv                      

                                                       

            elif len_rv == 2:

                if isinstance(rv[1], (Headers, dict, tuple, list)):

                    rv, headers = rv                   

                else:

                    rv, status = rv                                 

                                                

            else:

                raise TypeError(

                    "The view function did not return a valid response tuple."

                    " The tuple must have the form (body, status, headers),"

                    " (body, status), or (body, headers)."

                )



                                   

        if rv is None:

            raise TypeError(

                f"The view function for {request.endpoint!r} did not"

                " return a valid response. The function either returned"

                " None or ended without a return statement."

            )



                                                                 

        if not isinstance(rv, self.response_class):

            if isinstance(rv, (str, bytes, bytearray)) or isinstance(rv, cabc.Iterator):

                                                                              

                                                                             

                               

                rv = self.response_class(

                    rv,                   

                    status=status,

                    headers=headers,                          

                )

                status = headers = None

            elif isinstance(rv, (dict, list)):

                rv = self.json.response(rv)

            elif isinstance(rv, BaseResponse) or callable(rv):

                                                                          

                                           

                try:

                    rv = self.response_class.force_type(

                        rv,                          

                        request.environ,

                    )

                except TypeError as e:

                    raise TypeError(

                        f"{e}\nThe view function did not return a valid"

                        " response. The return type must be a string,"

                        " dict, list, tuple with headers or status,"

                        " Response instance, or WSGI callable, but it"

                        f" was a {type(rv).__name__}."

                    ).with_traceback(sys.exc_info()[2]) from None

            else:

                raise TypeError(

                    "The view function did not return a valid"

                    " response. The return type must be a string,"

                    " dict, list, tuple with headers or status,"

                    " Response instance, or WSGI callable, but it was a"

                    f" {type(rv).__name__}."

                )



        rv = t.cast(Response, rv)

                                              

        if status is not None:

            if isinstance(status, (str, bytes, bytearray)):

                rv.status = status

            else:

                rv.status_code = status



                                                       

        if headers:

            rv.headers.update(headers)



        return rv



    def preprocess_request(self) -> ft.ResponseReturnValue | None:
        """Preprocess the request before dispatching to view function.
        
        Returns:
            A response if preprocessing should stop, None to continue.
        """
        names = (None, *reversed(request.blueprints))



        for name in names:

            if name in self.url_value_preprocessors:

                for url_func in self.url_value_preprocessors[name]:

                    url_func(request.endpoint, request.view_args)



        for name in names:

            if name in self.before_request_funcs:

                for before_func in self.before_request_funcs[name]:

                    rv = self.ensure_sync(before_func)()



                    if rv is not None:

                        return rv                               



        return None



    def process_response(self, response: Response) -> Response:
        """Process the response after the view function returns.
        
        Args:
            response: The response object to process.
            
        Returns:
            The processed response object.
        """
        ctx = request_ctx._get_current_object()



        for func in ctx._after_request_functions:

            response = self.ensure_sync(func)(response)



        for name in chain(request.blueprints, (None,)):

            if name in self.after_request_funcs:

                for func in reversed(self.after_request_funcs[name]):

                    response = self.ensure_sync(func)(response)



        if not self.session_interface.is_null_session(ctx.session):

            self.session_interface.save_session(self, ctx.session, response)



        return response



    def do_teardown_request(
        self,
        exc: BaseException | None = _sentinel,
    ) -> None:
        """Execute teardown request handlers.
        
        Args:
            exc: The exception that occurred, if any.
        """
        if exc is _sentinel:

            exc = sys.exc_info()[1]



        for name in chain(request.blueprints, (None,)):

            if name in self.teardown_request_funcs:

                for func in reversed(self.teardown_request_funcs[name]):

                    self.ensure_sync(func)(exc)



        request_tearing_down.send(self, _async_wrapper=self.ensure_sync, exc=exc)



    def do_teardown_appcontext(
        self,
        exc: BaseException | None = _sentinel,
    ) -> None:
        """Execute teardown app context handlers.
        
        Args:
            exc: The exception that occurred, if any.
        """
        if exc is _sentinel:

            exc = sys.exc_info()[1]



        for func in reversed(self.teardown_appcontext_funcs):

            self.ensure_sync(func)(exc)



        appcontext_tearing_down.send(self, _async_wrapper=self.ensure_sync, exc=exc)



    def app_context(self) -> AppContext:
        """Create an application context.
        
        Returns:
            An AppContext instance for this application.
        """
        return AppContext(self)



    def request_context(self, environ: WSGIEnvironment) -> RequestContext:
        """Create a request context from a WSGI environment.
        
        Args:
            environ: The WSGI environment dictionary.
            
        Returns:
            A RequestContext instance.
        """
        return RequestContext(self, environ)



    def test_request_context(self, *args: t.Any, **kwargs: t.Any) -> RequestContext:
        """Create a request context for testing.
        
        Args:
            *args: Arguments passed to EnvironBuilder.
            **kwargs: Keyword arguments passed to EnvironBuilder.
            
        Returns:
            A RequestContext instance for testing.
        """
        from .testing import EnvironBuilder



        builder = EnvironBuilder(self, *args, **kwargs)



        try:

            return self.request_context(builder.get_environ())

        finally:

            builder.close()



    def wsgi_app(

        self, environ: WSGIEnvironment, start_response: StartResponse

    ) -> cabc.Iterable[bytes]:
        """The actual WSGI application.
        
        Args:
            environ: The WSGI environment.
            start_response: The WSGI start_response callable.
            
        Returns:
            An iterable of bytes representing the response body.
        """

        ctx = self.request_context(environ)

        error: BaseException | None = None

        try:

            try:

                ctx.push()

                response = self.full_dispatch_request()

            except Exception as e:

                error = e

                response = self.handle_exception(e)

            except:              

                error = sys.exc_info()[1]

                raise

            return response(environ, start_response)

        finally:

            if "werkzeug.debug.preserve_context" in environ:

                environ["werkzeug.debug.preserve_context"](_cv_app.get())

                environ["werkzeug.debug.preserve_context"](_cv_request.get())



            if error is not None and self.should_ignore_error(error):

                error = None



            ctx.pop(error)



    def __call__(
        self, environ: WSGIEnvironment, start_response: StartResponse
    ) -> cabc.Iterable[bytes]:
        """Make the Flask application callable as a WSGI application.
        
        Args:
            environ: The WSGI environment.
            start_response: The WSGI start_response callable.
            
        Returns:
            An iterable of bytes representing the response body.
        """
        return self.wsgi_app(environ, start_response)

