from __future__ import annotations



import collections.abc as c

import hashlib

import typing as t

from collections.abc import MutableMapping

from datetime import datetime

from datetime import timezone



from itsdangerous import BadSignature

from itsdangerous import URLSafeTimedSerializer

from werkzeug.datastructures import CallbackDict



from .json.tag import TaggedJSONSerializer



if t.TYPE_CHECKING:                    

    import typing_extensions as te



    from .app import Flask

    from .wrappers import Request

    from .wrappers import Response





class SessionMixin(MutableMapping[str, t.Any]):

    



    @property

    def permanent(self) -> bool:

        

        return self.get("_permanent", False)



    @permanent.setter

    def permanent(self, value: bool) -> None:

        self["_permanent"] = bool(value)



                                                                 

                                                                       

                                      

    new = False



                                                                     

                                                                 

                

    modified = True



                                                                   

                                                                        

                         

    accessed = True





class SecureCookieSession(CallbackDict[str, t.Any], SessionMixin):

    



                                                                      

                                                                    

                                                                

                                                                     

                                                                

    modified = False



                                                                     

                                                                      

                                                                        

                       

    accessed = False



    def __init__(

        self,

        initial: c.Mapping[str, t.Any] | c.Iterable[tuple[str, t.Any]] | None = None,

    ) -> None:

        def on_update(self: te.Self) -> None:

            self.modified = True

            self.accessed = True



        super().__init__(initial, on_update)



    def __getitem__(self, key: str) -> t.Any:

        self.accessed = True

        return super().__getitem__(key)



    def get(self, key: str, default: t.Any = None) -> t.Any:

        self.accessed = True

        return super().get(key, default)



    def setdefault(self, key: str, default: t.Any = None) -> t.Any:

        self.accessed = True

        return super().setdefault(key, default)





class NullSession(SecureCookieSession):

    



    def _fail(self, *args: t.Any, **kwargs: t.Any) -> t.NoReturn:

        raise RuntimeError(

            "The session is unavailable because no secret "

            "key was set.  Set the secret_key on the "

            "application to something unique and secret."

        )



    __setitem__ = __delitem__ = clear = pop = popitem = update = setdefault = _fail              

    del _fail





class SessionInterface:

    



                                                                         

                                                                 

                                                                      

                 

    null_session_class = NullSession



                                                                      

                                                                         

                                              

      

                             

    pickle_based = False



    def make_null_session(self, app: Flask) -> NullSession:

        

        return self.null_session_class()



    def is_null_session(self, obj: object) -> bool:

        

        return isinstance(obj, self.null_session_class)



    def get_cookie_name(self, app: Flask) -> str:

        

        return app.config["SESSION_COOKIE_NAME"]                               



    def get_cookie_domain(self, app: Flask) -> str | None:

        

        return app.config["SESSION_COOKIE_DOMAIN"]                               



    def get_cookie_path(self, app: Flask) -> str:

        

        return app.config["SESSION_COOKIE_PATH"] or app.config["APPLICATION_ROOT"]                               



    def get_cookie_httponly(self, app: Flask) -> bool:

        

        return app.config["SESSION_COOKIE_HTTPONLY"]                               



    def get_cookie_secure(self, app: Flask) -> bool:

        

        return app.config["SESSION_COOKIE_SECURE"]                               



    def get_cookie_samesite(self, app: Flask) -> str | None:

        

        return app.config["SESSION_COOKIE_SAMESITE"]                               



    def get_cookie_partitioned(self, app: Flask) -> bool:

        

        return app.config["SESSION_COOKIE_PARTITIONED"]                               



    def get_expiration_time(self, app: Flask, session: SessionMixin) -> datetime | None:

        

        if session.permanent:

            return datetime.now(timezone.utc) + app.permanent_session_lifetime

        return None



    def should_set_cookie(self, app: Flask, session: SessionMixin) -> bool:

        



        return session.modified or (

            session.permanent and app.config["SESSION_REFRESH_EACH_REQUEST"]

        )



    def open_session(self, app: Flask, request: Request) -> SessionMixin | None:

        

        raise NotImplementedError()



    def save_session(

        self, app: Flask, session: SessionMixin, response: Response

    ) -> None:

        

        raise NotImplementedError()





session_json_serializer = TaggedJSONSerializer()





def _lazy_sha1(string: bytes = b"") -> t.Any:

    

    return hashlib.sha1(string)





class SecureCookieSessionInterface(SessionInterface):

    



                                                                       

                                        

    salt = "cookie-session"

                                                                       

    digest_method = staticmethod(_lazy_sha1)

                                                                          

               

    key_derivation = "hmac"

                                                                     

                                                                       

                                          

    serializer = session_json_serializer

    session_class = SecureCookieSession



    def get_signing_serializer(self, app: Flask) -> URLSafeTimedSerializer | None:

        if not app.secret_key:

            return None



        keys: list[str | bytes] = []



        if fallbacks := app.config["SECRET_KEY_FALLBACKS"]:

            keys.extend(fallbacks)



        keys.append(app.secret_key)                                           

        return URLSafeTimedSerializer(

            keys,                          

            salt=self.salt,

            serializer=self.serializer,

            signer_kwargs={

                "key_derivation": self.key_derivation,

                "digest_method": self.digest_method,

            },

        )



    def open_session(self, app: Flask, request: Request) -> SecureCookieSession | None:

        s = self.get_signing_serializer(app)

        if s is None:

            return None

        val = request.cookies.get(self.get_cookie_name(app))

        if not val:

            return self.session_class()

        max_age = int(app.permanent_session_lifetime.total_seconds())

        try:

            data = s.loads(val, max_age=max_age)

            return self.session_class(data)

        except BadSignature:

            return self.session_class()



    def save_session(

        self, app: Flask, session: SessionMixin, response: Response

    ) -> None:

        name = self.get_cookie_name(app)

        domain = self.get_cookie_domain(app)

        path = self.get_cookie_path(app)

        secure = self.get_cookie_secure(app)

        partitioned = self.get_cookie_partitioned(app)

        samesite = self.get_cookie_samesite(app)

        httponly = self.get_cookie_httponly(app)



                                                                         

        if session.accessed:

            response.vary.add("Cookie")



                                                                    

                                                                     

        if not session:

            if session.modified:

                response.delete_cookie(

                    name,

                    domain=domain,

                    path=path,

                    secure=secure,

                    partitioned=partitioned,

                    samesite=samesite,

                    httponly=httponly,

                )

                response.vary.add("Cookie")



            return



        if not self.should_set_cookie(app, session):

            return



        expires = self.get_expiration_time(app, session)

        val = self.get_signing_serializer(app).dumps(dict(session))                            

        response.set_cookie(

            name,

            val,

            expires=expires,

            httponly=httponly,

            domain=domain,

            path=path,

            secure=secure,

            partitioned=partitioned,

            samesite=samesite,

        )

        response.vary.add("Cookie")

