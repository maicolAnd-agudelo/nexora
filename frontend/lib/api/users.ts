import "server-only";

import { api, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type User = components["schemas"]["UserResponse"];
export type UserRole = components["schemas"]["UserRole"];
export type Subscription = components["schemas"]["Subscription"];
export type UserCreate = components["schemas"]["UserCreate"];
export type UserUpdate = components["schemas"]["UserUpdate"];

const byId = (id: string) => ({ params: { path: { user_id: id } } });

export async function listUsers(role?: UserRole): Promise<User[]> {
  return unwrap(await api.GET("/users", { params: { query: role ? { role } : {} } }));
}

export async function getUser(id: string): Promise<User> {
  return unwrap(await api.GET("/users/{user_id}", byId(id)));
}

export async function createUser(body: UserCreate): Promise<User> {
  return unwrap(await api.POST("/users", { body }));
}

/** Nombre y correo. El rol y la contraseña tienen sus propios endpoints. */
export async function updateUser(id: string, body: UserUpdate): Promise<User> {
  return unwrap(await api.PATCH("/users/{user_id}", { ...byId(id), body }));
}

export async function deleteUser(id: string): Promise<void> {
  const result = await api.DELETE("/users/{user_id}", byId(id));
  if (!result.response.ok) unwrap(result);
}

export async function enableUser(id: string): Promise<User> {
  return unwrap(await api.POST("/users/{user_id}/enable", byId(id)));
}

export async function disableUser(id: string): Promise<User> {
  return unwrap(await api.POST("/users/{user_id}/disable", byId(id)));
}

/** Crea o reemplaza la suscripción completa. */
export async function setSubscription(id: string, body: Subscription): Promise<User> {
  return unwrap(await api.PUT("/users/{user_id}/subscription", { ...byId(id), body }));
}

/** Solo administradores: un suscriptor siempre tiene suscripción. */
export async function removeSubscription(id: string): Promise<User> {
  return unwrap(await api.DELETE("/users/{user_id}/subscription", byId(id)));
}

/** Suscriptor → administrador. Necesita la contraseña con la que entrará. */
export async function promoteUser(id: string, password: string): Promise<User> {
  return unwrap(await api.POST("/users/{user_id}/promote", { ...byId(id), body: { password } }));
}

export async function demoteUser(id: string): Promise<User> {
  return unwrap(await api.POST("/users/{user_id}/demote", byId(id)));
}

/** Contraseña de otro administrador. La propia se cambia en Mi cuenta. */
export async function changeUserPassword(id: string, password: string): Promise<User> {
  return unwrap(await api.POST("/users/{user_id}/password", { ...byId(id), body: { password } }));
}
