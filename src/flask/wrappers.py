from __future__ import annotations



import typing as t



from werkzeug.exceptions import BadRequest

from werkzeug.exceptions import HTTPException

from werkzeug.wrappers import Request as RequestBase

from werkzeug.wrappers import Response as ResponseBase



from . import json

from .globals import current_app

from .helpers import _split_blueprint_path



if t.TYPE_CHECKING:                    

    from werkzeug.routing import Rule





class Request(RequestBase):

    



    json_module: t.Any = json



                                                                   

                                                                   

                                                                 

                                                                   

                                                                         

                                                      

                                                    

                                                      

      

                            

    url_rule: Rule | None = None



                                                                          

                                                     

    view_args: dict[str, t.Any] | None = None



                                                                     

                                                                    

                                                                  

                         

    routing_exception: HTTPException | None = None



    _max_content_length: int | None = None

    _max_form_memory_size: int | None = None

    _max_form_parts: int | None = None



    @property

    def max_content_length(self) -> int | None:

        

        if self._max_content_length is not None:

            return self._max_content_length



        if not current_app:

            return super().max_content_length



        return current_app.config["MAX_CONTENT_LENGTH"]                               



    @max_content_length.setter

    def max_content_length(self, value: int | None) -> None:

        self._max_content_length = value



    @property

    def max_form_memory_size(self) -> int | None:

        

        if self._max_form_memory_size is not None:

            return self._max_form_memory_size



        if not current_app:

            return super().max_form_memory_size



        return current_app.config["MAX_FORM_MEMORY_SIZE"]                               



    @max_form_memory_size.setter

    def max_form_memory_size(self, value: int | None) -> None:

        self._max_form_memory_size = value



    @property                          

    def max_form_parts(self) -> int | None:

        

        if self._max_form_parts is not None:

            return self._max_form_parts



        if not current_app:

            return super().max_form_parts



        return current_app.config["MAX_FORM_PARTS"]                               



    @max_form_parts.setter

    def max_form_parts(self, value: int | None) -> None:

        self._max_form_parts = value



    @property

    def endpoint(self) -> str | None:

        

        if self.url_rule is not None:

            return self.url_rule.endpoint                               



        return None



    @property

    def blueprint(self) -> str | None:

        

        endpoint = self.endpoint



        if endpoint is not None and "." in endpoint:

            return endpoint.rpartition(".")[0]



        return None



    @property

    def blueprints(self) -> list[str]:

        

        name = self.blueprint



        if name is None:

            return []



        return _split_blueprint_path(name)



    def _load_form_data(self) -> None:

        super()._load_form_data()



                                                                          

                                                                

        if (

            current_app

            and current_app.debug

            and self.mimetype != "multipart/form-data"

            and not self.files

        ):

            from .debughelpers import attach_enctype_error_multidict



            attach_enctype_error_multidict(self)



    def on_json_loading_failed(self, e: ValueError | None) -> t.Any:

        try:

            return super().on_json_loading_failed(e)

        except BadRequest as ebr:

            if current_app and current_app.debug:

                raise



            raise BadRequest() from ebr





class Response(ResponseBase):

    



    default_mimetype: str | None = "text/html"



    json_module = json



    autocorrect_location_header = False



    @property

    def max_cookie_size(self) -> int:                

        

        if current_app:

            return current_app.config["MAX_COOKIE_SIZE"]                               



                                                              

        return super().max_cookie_size

