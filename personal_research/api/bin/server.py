from personal_research.api.bin.develop import check_code_rules
from personal_research.api.config import is_develop
from personal_research.api.config import get_server_config
from personal_research.api.server.server import personal_research_api
from personal_research.api.server import middleware
from personal_research.api.server.router import Router
from personal_research.api.server.lifecycle import Lifecycle
from personal_research.api.endpoint import system
from personal_research.api.endpoint import auth
from personal_research.api.endpoint import user
from personal_research.api.endpoint import setting
from personal_research.api.endpoint import login
from personal_research.api.endpoint import space
from personal_research.api.endpoint import material
from personal_research.api.endpoint import conversation
from personal_research.api.endpoint import model
from personal_research.api.endpoint import skill
from personal_research.api.endpoint import trash
from personal_research.api.endpoint import collected
from personal_research.api.endpoint import opened
from personal_research.api.endpoint import collect_job
from personal_research.api.infrastructure.cipher.fernet.client import fernet
from personal_research.api.server import exception


# #
# develop

check_code_rules()


# #
# server

server = personal_research_api()

# middleware
server.middleware(middleware.cors(get_server_config().CORS_ORIGINS))
server.middleware(middleware.proxy_headers())

# lifecycle
server.lifecycle(Lifecycle(on_startup=[fernet.check]))

# #
# router

# system
server.router(
    Router(path="/api/health", methods=["GET"], endpoint=system.get_health)
)

# auth
server.router(
    Router(path="/api/auth/me", methods=["GET"], endpoint=auth.get_me)
)
server.router(
    Router(path="/api/auth/login", methods=["POST"], endpoint=auth.post_login)
)
server.router(
    Router(path="/api/auth/logout", methods=["POST"], endpoint=auth.post_logout)
)
server.router(
    Router(path="/api/auth/password", methods=["POST"], endpoint=auth.post_password)
)

# user
server.router(
    Router(path="/api/users", methods=["GET"], endpoint=user.get_users)
)
server.router(
    Router(path="/api/users/deleted", methods=["GET"], endpoint=user.get_deleted)
)
server.router(
    Router(path="/api/users", methods=["POST"], endpoint=user.post_create)
)
server.router(
    Router(path="/api/users/{id}/restore", methods=["POST"], endpoint=user.post_restore)
)
server.router(
    Router(path="/api/users/{id}", methods=["DELETE"], endpoint=user.delete_user)
)

# setting
server.router(
    Router(path="/api/settings", methods=["GET"], endpoint=setting.get_settings)
)
server.router(
    Router(path="/api/settings", methods=["PUT"], endpoint=setting.put_settings)
)

# login
server.router(
    Router(path="/api/login", methods=["GET"], endpoint=login.get_login)
)
server.router(
    Router(path="/api/login", methods=["POST"], endpoint=login.post_login)
)
server.router(
    Router(path="/api/login", methods=["DELETE"], endpoint=login.delete_login)
)

# space
server.router(
    Router(path="/api/spaces", methods=["GET"], endpoint=space.get_search)
)
server.router(
    Router(path="/api/spaces/{space_id}", methods=["GET"], endpoint=space.get_detail)
)
server.router(
    Router(path="/api/spaces", methods=["POST"], endpoint=space.post_create)
)
server.router(
    Router(path="/api/spaces/{space_id}", methods=["PUT"], endpoint=space.put_update)
)
server.router(
    Router(path="/api/spaces/{space_id}", methods=["DELETE"], endpoint=space.delete_space)
)
server.router(
    Router(path="/api/spaces/{space_id}/materials", methods=["POST"], endpoint=space.post_material)
)

# material
server.router(
    Router(path="/api/materials/{material_id}", methods=["GET"], endpoint=material.get_detail)
)
server.router(
    Router(path="/api/materials/{material_id}", methods=["PUT"], endpoint=material.put_update)
)
server.router(
    Router(path="/api/materials/{material_id}", methods=["DELETE"], endpoint=material.delete_material)
)

# conversation
server.router(
    Router(path="/api/conversations", methods=["GET"], endpoint=conversation.get_search_by_collected)
)
server.router(
    Router(path="/api/{domain}/conversations", methods=["GET"], endpoint=conversation.get_search)
)
server.router(
    Router(path="/api/{domain}/conversations/{conversation_id}", methods=["GET"], endpoint=conversation.get_detail)
)
server.router(
    Router(path="/api/{domain}/conversations", methods=["POST"], endpoint=conversation.post_create)
)
server.router(
    Router(path="/api/{domain}/conversations/{conversation_id}", methods=["PUT"], endpoint=conversation.put_update)
)
server.router(
    Router(path="/api/{domain}/conversations/{conversation_id}", methods=["DELETE"], endpoint=conversation.delete_conversation)
)
server.router(
    Router(path="/api/{domain}/conversations/{conversation_id}/messages", methods=["POST"], endpoint=conversation.post_message)
)
server.router(
    Router(path="/api/{domain}/conversations/{conversation_id}/retry", methods=["POST"], endpoint=conversation.post_retry)
)
server.router(
    Router(path="/api/{domain}/conversations/{conversation_id}/cancel", methods=["POST"], endpoint=conversation.post_cancel)
)

# model
server.router(
    Router(path="/api/models", methods=["GET"], endpoint=model.get_search)
)

# skill
server.router(
    Router(path="/api/skills", methods=["GET"], endpoint=skill.get_search)
)

# trash
server.router(
    Router(path="/api/trash", methods=["GET"], endpoint=trash.get_search)
)
server.router(
    Router(path="/api/trash/restore", methods=["POST"], endpoint=trash.post_restore)
)

# collected
server.router(
    Router(path="/api/tree", methods=["GET"], endpoint=collected.get_tree)
)
server.router(
    Router(path="/api/file", methods=["GET"], endpoint=collected.get_file)
)
server.router(
    Router(path="/api/raw", methods=["GET"], endpoint=collected.get_raw)
)
server.router(
    Router(path="/api/meta", methods=["GET"], endpoint=collected.get_meta)
)
server.router(
    Router(path="/api/search", methods=["GET"], endpoint=collected.get_search)
)

# opened
server.router(
    Router(path="/api/opened", methods=["POST"], endpoint=opened.post_opened)
)

# collect
server.router(
    Router(path="/api/collect", methods=["GET"], endpoint=collect_job.get_jobs)
)
server.router(
    Router(path="/api/collect/{id}", methods=["GET"], endpoint=collect_job.get_job)
)
server.router(
    Router(path="/api/collect", methods=["POST"], endpoint=collect_job.post_job)
)

# exception handler
server.exception_handler(exception.client())
server.exception_handler(exception.internal())

# app
app = server.app()


# #
# run

if __name__ == "__main__":
    import uvicorn

    config = get_server_config()

    uvicorn.run(
        app="personal_research.api.bin.server:app",
        host=config.HOST,
        port=config.PORT,
        reload=is_develop(),
    )
