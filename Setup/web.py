# Special Thanks to NandhaxD

from aiohttp import web
import asyncio, aiohttp, logging, traceback

log = logging.getLogger("Hazel.web")

routes = web.RouteTableDef()

@routes.get('/', allow_head=True)
async def hello(request):
    return web.Response(text="Hazel running!")

def web_server():
    app = web.Application()
    app.add_routes(routes)
    return app

async def keep_alive(WEB_URL: str, WEB_SLEEP: int):
    if WEB_URL:
        while True:
            await asyncio.sleep(WEB_SLEEP)
            try:
                async with aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as session:
                    async with session.get(WEB_URL) as resp:
                        log.info(
                            "Pinged {} with response: {}".format(
                                WEB_URL, resp.status
                            )
                        )
            except asyncio.TimeoutError:
                log.warning("Couldn't connect to the site URL..!")
            except Exception:
                log.error(traceback.format_exc())
                
async def start_services(WEB_URL: str, WEB_SLEEP: int = 3*60, BIND_ADDRESS: str = "0.0.0.0", PORT: int = 8080):    
        server = web.AppRunner(web_server())
        await server.setup()
        await web.TCPSite(server, BIND_ADDRESS, PORT).start()
        log.info("Web Server Initialized Successfully")
        log.info("=========== Service Startup Complete ===========")
  
        asyncio.create_task(keep_alive(WEB_URL, WEB_SLEEP))
        log.info("Keep Alive Service Started")
        log.info("=========== Initializing Web Server ===========")
        
