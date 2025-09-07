from __future__ import annotations



import logging

import os

import sys

import typing as t

from datetime import timedelta

from itertools import chain



from werkzeug.exceptions import Aborter

from werkzeug.exceptions import BadRequest

from werkzeug.exceptions import BadRequestKeyError

from werkzeug.routing import BuildError

from werkzeug.routing import Map

from werkzeug.routing import Rule

from werkzeug.sansio.response import Response

from werkzeug.utils import cached_property

from werkzeug.utils import redirect as _wz_redirect



from .. import typing as ft

from ..config import Config

from ..config import ConfigAttribute

from ..ctx import _AppCtxGlobals

from ..helpers import _split_blueprint_path

from ..helpers import get_debug_flag

from ..json.provider import DefaultJSONProvider

from ..json.provider import JSONProvider

from ..logging import create_logger

from ..templating import DispatchingJinjaLoader

from ..templating import Environment

from .scaffold import _endpoint_from_view_func

from .scaffold import find_package

from .scaffold import Scaffold

from .scaffold import setupmethod



if t.TYPE_CHECKING:                    

    from werkzeug.wrappers import Response as BaseResponse



    from ..testing import FlaskClient

    from ..testing import FlaskCliRunner

    from .blueprints import Blueprint



T_shell_context_processor = t.TypeVar(

    "T_shell_context_processor", bound=ft.ShellContextProcessorCallable

)

T_teardown = t.TypeVar("T_teardown", bound=ft.TeardownCallable)

T_template_filter = t.TypeVar("T_template_filter", bound=ft.TemplateFilterCallable)

T_template_global = t.TypeVar("T_template_global", bound=ft.TemplateGlobalCallable)

T_template_test = t.TypeVar("T_template_test", bound=ft.TemplateTestCallable)





def _make_timedelta(value: timedelta | int | None) -> timedelta | None:

    if value is None or isinstance(value, timedelta):

        return value



    return timedelta(seconds=value)





class App(Scaffold):

    



                                                                      

                                                       

                                                           

                               

      

                                                        

      

                            

    aborter_class = Aborter



                                                        

      

                             

    jinja_environment = Environment



                                                                

      

                                            

      

                                                

                                                                  

                                                                         

                                                                               

      

                                                                           

                                                                       

                                                        

      

                             

    app_ctx_globals_class = _AppCtxGlobals



                                                                       

                                          

      

                                            

      

                                                    

                                                                         

      

                             

    config_class = Config



                                                                         

                                                                       

                                                                

                                                                      

      

                                                                          

                                       

      

                                                                     

                                                             

    testing = ConfigAttribute[bool]("TESTING")



                                                                       

                                                                        

                                                           

      

                                                                     

                                                                  

    secret_key = ConfigAttribute[str | bytes | None]("SECRET_KEY")



                                                                         

                                                                         

                                                       

      

                                                                     

                                                                     

                             

    permanent_session_lifetime = ConfigAttribute[timedelta](

        "PERMANENT_SESSION_LIFETIME",

        get_converter=_make_timedelta,                          

    )



    json_provider_class: type[JSONProvider] = DefaultJSONProvider

    """A subclass of :class:`~flask.json.provider.JSONProvider`. An
    instance is created and assigned to :attr:`app.json` when creating
    the app.

    The default, :class:`~flask.json.provider.DefaultJSONProvider`, uses
    Python's built-in :mod:`json` library. A different provider can use
    a different JSON library.

    .. versionadded:: 2.2
    """



                                                          

                                                                     

                                                                    

                      

      

                                

                                                                      

                                

      

    jinja_options: dict[str, t.Any] = {}



                                                                     

                                                                         

      

                            

    url_rule_class = Rule



                                                                  

                                                                           

      

                              

    url_map_class = Map



                                                                      

                                                                     

      

                            

    test_client_class: type[FlaskClient] | None = None



                                                                 

                                                             

                                                                     

                                              

      

                            

    test_cli_runner_class: type[FlaskCliRunner] | None = None



    default_config: dict[str, t.Any]

    response_class: type[Response]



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

    ) -> None:

        super().__init__(

            import_name=import_name,

            static_folder=static_folder,

            static_url_path=static_url_path,

            template_folder=template_folder,

            root_path=root_path,

        )



        if instance_path is None:

            instance_path = self.auto_find_instance_path()

        elif not os.path.isabs(instance_path):

            raise ValueError(

                "If an instance path is provided it must be absolute."

                " A relative path was given instead."

            )



                                                 

          

                                

        self.instance_path = instance_path



                                                                         

                                                                            

                                       

        self.config = self.make_config(instance_relative_config)



                                                          

                                                                      

                                                                    

          

                                

                                                                   

        self.aborter = self.make_aborter()



        self.json: JSONProvider = self.json_provider_class(self)

        """Provides access to JSON methods. Functions in ``flask.json``
        will call methods on this provider when the application context
        is active. Used for handling JSON requests and responses.

        An instance of :attr:`json_provider_class`. Can be customized by
        changing that attribute on a subclass, or by assigning to this
        attribute afterwards.

        The default, :class:`~flask.json.provider.DefaultJSONProvider`,
        uses Python's built-in :mod:`json` library. A different provider
        can use a different JSON library.

        .. versionadded:: 2.2
        """



                                                 

                                                                        

                                                                       

                                                                     

                                                                      

                                                                  

          

                                

        self.url_build_error_handlers: list[

            t.Callable[[Exception, str, dict[str, t.Any]], str]

        ] = []



                                                                           

                                                                         

                                                                               

                          

          

                                

        self.teardown_appcontext_funcs: list[ft.TeardownCallable] = []



                                                                         

                                           

          

                                 

        self.shell_context_processors: list[ft.ShellContextProcessorCallable] = []



                                                                    

                                                                    

                                                                      

                                                  

          

                                

        self.blueprints: dict[str, Blueprint] = {}



                                                                              

                                                                              

                          

          

                                                                              

                                                                           

                     

          

                                

        self.extensions: dict[str, t.Any] = {}



                                                                             

                                                                            

                                                          

          

                                                        

          

                                                 

                                             

                                             

                                           

                                                                              

                                                          

          

                                   

                                                            

        self.url_map = self.url_map_class(host_matching=host_matching)



        self.subdomain_matching = subdomain_matching



                                                                           

                  

        self._got_first_request = False



    def _check_setup_finished(self, f_name: str) -> None:

        if self._got_first_request:

            raise AssertionError(

                f"The setup method '{f_name}' can no longer be called"

                " on the application. It has already handled its first"

                " request, any changes will not be applied"

                " consistently.\n"

                "Make sure all imports, decorators, functions, etc."

                " needed to set up the application are done before"

                " running it."

            )



    @cached_property

    def name(self) -> str:

        

        if self.import_name == "__main__":

            fn: str | None = getattr(sys.modules["__main__"], "__file__", None)

            if fn is None:

                return "__main__"

            return os.path.splitext(os.path.basename(fn))[0]

        return self.import_name



    @cached_property

    def logger(self) -> logging.Logger:

        

        return create_logger(self)



    @cached_property

    def jinja_env(self) -> Environment:

        

        return self.create_jinja_environment()



    def create_jinja_environment(self) -> Environment:

        raise NotImplementedError()



    def make_config(self, instance_relative: bool = False) -> Config:

        

        root_path = self.root_path

        if instance_relative:

            root_path = self.instance_path

        defaults = dict(self.default_config)

        defaults["DEBUG"] = get_debug_flag()

        return self.config_class(root_path, defaults)



    def make_aborter(self) -> Aborter:

        

        return self.aborter_class()



    def auto_find_instance_path(self) -> str:

        

        prefix, package_path = find_package(self.import_name)

        if prefix is None:

            return os.path.join(package_path, "instance")

        return os.path.join(prefix, "var", f"{self.name}-instance")



    def create_global_jinja_loader(self) -> DispatchingJinjaLoader:

        

        return DispatchingJinjaLoader(self)



    def select_jinja_autoescape(self, filename: str) -> bool:

        

        if filename is None:

            return True

        return filename.endswith((".html", ".htm", ".xml", ".xhtml", ".svg"))



    @property

    def debug(self) -> bool:

        

        return self.config["DEBUG"]                               



    @debug.setter

    def debug(self, value: bool) -> None:

        self.config["DEBUG"] = value



        if self.config["TEMPLATES_AUTO_RELOAD"] is None:

            self.jinja_env.auto_reload = value



    @setupmethod

    def register_blueprint(self, blueprint: Blueprint, **options: t.Any) -> None:

        

        blueprint.register(self, options)



    def iter_blueprints(self) -> t.ValuesView[Blueprint]:

        

        return self.blueprints.values()



    @setupmethod

    def add_url_rule(

        self,

        rule: str,

        endpoint: str | None = None,

        view_func: ft.RouteCallable | None = None,

        provide_automatic_options: bool | None = None,

        **options: t.Any,

    ) -> None:

        if endpoint is None:

            endpoint = _endpoint_from_view_func(view_func)                

        options["endpoint"] = endpoint

        methods = options.pop("methods", None)



                                                                         

                                                                         

                                             

        if methods is None:

            methods = getattr(view_func, "methods", None) or ("GET",)

        if isinstance(methods, str):

            raise TypeError(

                "Allowed methods must be a list of strings, for"

                ' example: @app.route(..., methods=["POST"])'

            )

        methods = {item.upper() for item in methods}



                                             

        required_methods: set[str] = set(getattr(view_func, "required_methods", ()))



                                                                      

                                                      

        if provide_automatic_options is None:

            provide_automatic_options = getattr(

                view_func, "provide_automatic_options", None

            )



        if provide_automatic_options is None:

            if "OPTIONS" not in methods and self.config["PROVIDE_AUTOMATIC_OPTIONS"]:

                provide_automatic_options = True

                required_methods.add("OPTIONS")

            else:

                provide_automatic_options = False



                                       

        methods |= required_methods



        rule_obj = self.url_rule_class(rule, methods=methods, **options)

        rule_obj.provide_automatic_options = provide_automatic_options                              



        self.url_map.add(rule_obj)

        if view_func is not None:

            old_func = self.view_functions.get(endpoint)

            if old_func is not None and old_func != view_func:

                raise AssertionError(

                    "View function mapping is overwriting an existing"

                    f" endpoint function: {endpoint}"

                )

            self.view_functions[endpoint] = view_func



    @t.overload

    def template_filter(self, name: T_template_filter) -> T_template_filter: ...

    @t.overload

    def template_filter(

        self, name: str | None = None

    ) -> t.Callable[[T_template_filter], T_template_filter]: ...

    @setupmethod

    def template_filter(

        self, name: T_template_filter | str | None = None

    ) -> T_template_filter | t.Callable[[T_template_filter], T_template_filter]:

        

        if callable(name):

            self.add_template_filter(name)

            return name



        def decorator(f: T_template_filter) -> T_template_filter:

            self.add_template_filter(f, name=name)

            return f



        return decorator



    @setupmethod

    def add_template_filter(

        self, f: ft.TemplateFilterCallable, name: str | None = None

    ) -> None:

        

        self.jinja_env.filters[name or f.__name__] = f



    @t.overload

    def template_test(self, name: T_template_test) -> T_template_test: ...

    @t.overload

    def template_test(

        self, name: str | None = None

    ) -> t.Callable[[T_template_test], T_template_test]: ...

    @setupmethod

    def template_test(

        self, name: T_template_test | str | None = None

    ) -> T_template_test | t.Callable[[T_template_test], T_template_test]:

        

        if callable(name):

            self.add_template_test(name)

            return name



        def decorator(f: T_template_test) -> T_template_test:

            self.add_template_test(f, name=name)

            return f



        return decorator



    @setupmethod

    def add_template_test(

        self, f: ft.TemplateTestCallable, name: str | None = None

    ) -> None:

        

        self.jinja_env.tests[name or f.__name__] = f



    @t.overload

    def template_global(self, name: T_template_global) -> T_template_global: ...

    @t.overload

    def template_global(

        self, name: str | None = None

    ) -> t.Callable[[T_template_global], T_template_global]: ...

    @setupmethod

    def template_global(

        self, name: T_template_global | str | None = None

    ) -> T_template_global | t.Callable[[T_template_global], T_template_global]:

        

        if callable(name):

            self.add_template_global(name)

            return name



        def decorator(f: T_template_global) -> T_template_global:

            self.add_template_global(f, name=name)

            return f



        return decorator



    @setupmethod

    def add_template_global(

        self, f: ft.TemplateGlobalCallable, name: str | None = None

    ) -> None:

        

        self.jinja_env.globals[name or f.__name__] = f



    @setupmethod

    def teardown_appcontext(self, f: T_teardown) -> T_teardown:

        

        self.teardown_appcontext_funcs.append(f)

        return f



    @setupmethod

    def shell_context_processor(

        self, f: T_shell_context_processor

    ) -> T_shell_context_processor:

        

        self.shell_context_processors.append(f)

        return f



    def _find_error_handler(

        self, e: Exception, blueprints: list[str]

    ) -> ft.ErrorHandlerCallable | None:

        

        exc_class, code = self._get_exc_class_and_code(type(e))

        names = (*blueprints, None)



        for c in (code, None) if code is not None else (None,):

            for name in names:

                handler_map = self.error_handler_spec[name][c]



                if not handler_map:

                    continue



                for cls in exc_class.__mro__:

                    handler = handler_map.get(cls)



                    if handler is not None:

                        return handler

        return None



    def trap_http_exception(self, e: Exception) -> bool:

        

        if self.config["TRAP_HTTP_EXCEPTIONS"]:

            return True



        trap_bad_request = self.config["TRAP_BAD_REQUEST_ERRORS"]



                                                 

        if (

            trap_bad_request is None

            and self.debug

            and isinstance(e, BadRequestKeyError)

        ):

            return True



        if trap_bad_request:

            return isinstance(e, BadRequest)



        return False



    def should_ignore_error(self, error: BaseException | None) -> bool:

        

        return False



    def redirect(self, location: str, code: int = 302) -> BaseResponse:

        

        return _wz_redirect(

            location,

            code=code,

            Response=self.response_class,                          

        )



    def inject_url_defaults(self, endpoint: str, values: dict[str, t.Any]) -> None:

        

        names: t.Iterable[str | None] = (None,)



                                                                    

                                                              

        if "." in endpoint:

            names = chain(

                names, reversed(_split_blueprint_path(endpoint.rpartition(".")[0]))

            )



        for name in names:

            if name in self.url_default_functions:

                for func in self.url_default_functions[name]:

                    func(endpoint, values)



    def handle_url_build_error(

        self, error: BuildError, endpoint: str, values: dict[str, t.Any]

    ) -> str:

        

        for handler in self.url_build_error_handlers:

            try:

                rv = handler(error, endpoint, values)

            except BuildError as e:

                                                           

                error = e

            else:

                if rv is not None:

                    return rv



                                                                      

                                  

        if error is sys.exc_info()[1]:

            raise



        raise error

