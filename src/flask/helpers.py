from __future__ import annotations



import importlib.util

import os

import sys

import typing as t

from datetime import datetime

from functools import cache

from functools import update_wrapper



import werkzeug.utils

from werkzeug.exceptions import abort as _wz_abort

from werkzeug.utils import redirect as _wz_redirect

from werkzeug.wrappers import Response as BaseResponse



from .globals import _cv_app

from .globals import _cv_request

from .globals import current_app

from .globals import request

from .globals import request_ctx

from .globals import session

from .signals import message_flashed



if t.TYPE_CHECKING:                    

    from .wrappers import Response





def get_debug_flag() -> bool:
    """Get the debug flag from environment variables.
    
    Returns:
        True if debug mode is enabled, False otherwise.
    """
    val = os.environ.get("FLASK_DEBUG")

    return bool(val and val.lower() not in {"0", "false", "no"})





def get_load_dotenv(default: bool = True) -> bool:
    """Determine if .env files should be loaded.
    
    Args:
        default: Default value if environment variable is not set.
        
    Returns:
        True if .env files should be loaded, False otherwise.
    """
    val = os.environ.get("FLASK_SKIP_DOTENV")



    if not val:

        return default



    return val.lower() in ("0", "false", "no")





@t.overload

def stream_with_context(

    generator_or_function: t.Iterator[t.AnyStr],

) -> t.Iterator[t.AnyStr]: ...





@t.overload

def stream_with_context(

    generator_or_function: t.Callable[..., t.Iterator[t.AnyStr]],

) -> t.Callable[[t.Iterator[t.AnyStr]], t.Iterator[t.AnyStr]]: ...





def stream_with_context(
    generator_or_function: t.Iterator[t.AnyStr] | t.Callable[..., t.Iterator[t.AnyStr]],
) -> t.Iterator[t.AnyStr] | t.Callable[[t.Iterator[t.AnyStr]], t.Iterator[t.AnyStr]]:
    """Stream data while preserving the request context.
    
    Args:
        generator_or_function: A generator or function that returns a generator.
        
    Returns:
        A generator that preserves the request context.
        
    Raises:
        RuntimeError: If called outside of a request context.
    """
    try:

        gen = iter(generator_or_function)                          

    except TypeError:



        def decorator(*args: t.Any, **kwargs: t.Any) -> t.Any:

            gen = generator_or_function(*args, **kwargs)                          

            return stream_with_context(gen)



        return update_wrapper(decorator, generator_or_function)                          



    def generator() -> t.Iterator[t.AnyStr]:

        if (req_ctx := _cv_request.get(None)) is None:

            raise RuntimeError(

                "'stream_with_context' can only be used when a request"

                " context is active, such as in a view function."

            )



        app_ctx = _cv_app.get()

                                                                            

                                                                           

                                                                            

                               

        yield None                      



                                                                          

                                                                

        with app_ctx, req_ctx:

            try:

                yield from gen

            finally:

                                                                    

                if hasattr(gen, "close"):

                    gen.close()



                                                                              

                                                                         

                                                   

    wrapped_g = generator()

    next(wrapped_g)

    return wrapped_g





def make_response(*args: t.Any) -> Response:
    """Create a response object from the given arguments.
    
    Args:
        *args: Arguments to create the response from.
        
    Returns:
        A Response object.
    """
    if not args:

        return current_app.response_class()

    if len(args) == 1:

        args = args[0]

    return current_app.make_response(args)





def url_for(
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
    """
    return current_app.url_for(

        endpoint,

        _anchor=_anchor,

        _method=_method,

        _scheme=_scheme,

        _external=_external,

        **values,

    )





def redirect(
    location: str, code: int = 302, Response: type[BaseResponse] | None = None
) -> BaseResponse:
    """Create a redirect response.
    
    Args:
        location: The URL to redirect to.
        code: The HTTP status code for the redirect.
        Response: The response class to use.
        
    Returns:
        A redirect response.
    """
    if current_app:

        return current_app.redirect(location, code=code)



    return _wz_redirect(location, code=code, Response=Response)





def abort(code: int | BaseResponse, *args: t.Any, **kwargs: t.Any) -> t.NoReturn:
    """Abort the current request with an HTTP error.
    
    Args:
        code: HTTP status code or response object.
        *args: Additional arguments for the error.
        **kwargs: Additional keyword arguments for the error.
        
    Raises:
        HTTPException: The HTTP error with the given status code.
    """
    if current_app:

        current_app.aborter(code, *args, **kwargs)



    _wz_abort(code, *args, **kwargs)





def get_template_attribute(template_name: str, attribute: str) -> t.Any:
    """Get an attribute from a template module.
    
    Args:
        template_name: The name of the template.
        attribute: The attribute name to get.
        
    Returns:
        The value of the template attribute.
    """
    return getattr(current_app.jinja_env.get_template(template_name).module, attribute)





def flash(message: str, category: str = "message") -> None:
    """Flash a message to be displayed on the next request.
    
    Args:
        message: The message to flash.
        category: The category of the message (e.g., 'error', 'info').
    """
    flashes = session.get("_flashes", [])

    flashes.append((category, message))

    session["_flashes"] = flashes

    app = current_app._get_current_object()                

    message_flashed.send(

        app,

        _async_wrapper=app.ensure_sync,

        message=message,

        category=category,

    )





def get_flashed_messages(
    with_categories: bool = False, category_filter: t.Iterable[str] = ()
) -> list[str] | list[tuple[str, str]]:
    """Get flashed messages from the session.
    
    Args:
        with_categories: Whether to include message categories.
        category_filter: Filter messages by these categories.
        
    Returns:
        List of messages, optionally with categories as tuples.
    """
    flashes = request_ctx.flashes

    if flashes is None:

        flashes = session.pop("_flashes") if "_flashes" in session else []

        request_ctx.flashes = flashes

    if category_filter:

        flashes = list(filter(lambda f: f[0] in category_filter, flashes))

    if not with_categories:

        return [x[1] for x in flashes]

    return flashes





def _prepare_send_file_kwargs(**kwargs: t.Any) -> dict[str, t.Any]:
    """Prepare keyword arguments for sending files.
    
    Args:
        **kwargs: Keyword arguments for file sending.
        
    Returns:
        Updated keyword arguments with Flask-specific settings.
    """
    if kwargs.get("max_age") is None:

        kwargs["max_age"] = current_app.get_send_file_max_age



    kwargs.update(

        environ=request.environ,

        use_x_sendfile=current_app.config["USE_X_SENDFILE"],

        response_class=current_app.response_class,

        _root_path=current_app.root_path,

    )

    return kwargs





def send_file(
    path_or_file: os.PathLike[t.AnyStr] | str | t.IO[bytes],
    mimetype: str | None = None,
    as_attachment: bool = False,
    download_name: str | None = None,
    conditional: bool = True,
    etag: bool | str = True,
    last_modified: datetime | int | float | None = None,
    max_age: None | (int | t.Callable[[str | None], int | None]) = None,
) -> Response:
    """Send a file to the client.
    
    Args:
        path_or_file: Path to file or file-like object.
        mimetype: MIME type of the file.
        as_attachment: Whether to send as attachment.
        download_name: Name for the downloaded file.
        conditional: Enable conditional responses.
        etag: Enable ETag generation.
        last_modified: Last modified timestamp.
        max_age: Cache max age in seconds.
        
    Returns:
        A Response object with the file contents.
    """
    return werkzeug.utils.send_file(

        **_prepare_send_file_kwargs(

            path_or_file=path_or_file,

            environ=request.environ,

            mimetype=mimetype,

            as_attachment=as_attachment,

            download_name=download_name,

            conditional=conditional,

            etag=etag,

            last_modified=last_modified,

            max_age=max_age,

        )

    )





def send_from_directory(
    directory: os.PathLike[str] | str,
    path: os.PathLike[str] | str,
    **kwargs: t.Any,
) -> Response:
    """Send a file from a directory.
    
    Args:
        directory: The directory containing the file.
        path: The path to the file within the directory.
        **kwargs: Additional arguments passed to send_file.
        
    Returns:
        A Response object with the file contents.
    """
    return werkzeug.utils.send_from_directory(

        directory, path, **_prepare_send_file_kwargs(**kwargs)

    )





def get_root_path(import_name: str) -> str:
    """Get the root path for a module.
    
    Args:
        import_name: The name of the module.
        
    Returns:
        The root path of the module.
        
    Raises:
        RuntimeError: If no root path can be found.
    """
    mod = sys.modules.get(import_name)



    if mod is not None and hasattr(mod, "__file__") and mod.__file__ is not None:

        return os.path.dirname(os.path.abspath(mod.__file__))



                                     

    try:

        spec = importlib.util.find_spec(import_name)



        if spec is None:

            raise ValueError

    except (ImportError, ValueError):

        loader = None

    else:

        loader = spec.loader



                                                                  

                                                                     

                                         

    if loader is None:

        return os.getcwd()



    if hasattr(loader, "get_filename"):

        filepath = loader.get_filename(import_name)                   

    else:

                               

        __import__(import_name)

        mod = sys.modules[import_name]

        filepath = getattr(mod, "__file__", None)



                                                                  

                                                                     

                                                        

        if filepath is None:

            raise RuntimeError(

                "No root path can be found for the provided module"

                f" {import_name!r}. This can happen because the module"

                " came from an import hook that does not provide file"

                " name information or because it's a namespace package."

                " In this case the root path needs to be explicitly"

                " provided."

            )



                                                                            

    return os.path.dirname(os.path.abspath(filepath))                               





@cache
def _split_blueprint_path(name: str) -> list[str]:
    """Split a blueprint path into its components.
    
    Args:
        name: The blueprint name to split.
        
    Returns:
        List of blueprint path components.
    """
    out: list[str] = [name]



    if "." in name:

        out.extend(_split_blueprint_path(name.rpartition(".")[0]))



    return out

