import { auth } from "@/auth";

export default auth;

export const config = {
  // Match all paths except static files and API routes (except auth)
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
};
