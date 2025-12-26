(function (global) {
  if (typeof global.apiRequest !== "function") {
    console.error(
      "[AdminApi] apiRequest not found. Make sure ../js/auth-core.js is loaded BEFORE admin-api.js"
    );
  }

  const AdminApi = {

    async getDashboardStats() {
      return await apiRequest("/admin/dashboard", {
        method: "GET",
      });
    },

    async listModels() {
      return await apiRequest("/admin/models", {
        method: "GET",
      });
    },

    async uploadModel(file, version = null) {
      const formData = new FormData();
      formData.append("file", file);
      if (version) {
        formData.append("version", version);
      }
      return await apiRequest("/admin/models/upload", {
        method: "POST",
        body: formData,
      });
    },

    async activateModel(modelId) {
      return await apiRequest(`/admin/models/${modelId}/activate`, {
        method: "POST",
      });
    },

    async deactivateModel(modelId) {
      return await apiRequest(`/admin/models/${modelId}/deactivate`, {
        method: "POST",
      });
    },

    async deleteModel(modelId) {
      return await apiRequest(`/admin/models/${modelId}`, {
        method: "DELETE",
      });
    },

    async listUsers() {
      return await apiRequest("/admin/users", {
        method: "GET",
      });
    },

    async createUser(login, password, role) {
      return await apiRequest("/admin/users", {
        method: "POST",
        body: { login, password, role },
      });
    },

    async updateUserRole(userId, role) {
      return await apiRequest(`/admin/users/${userId}/role`, {
        method: "PATCH",
        body: { role },
      });
    },

    async updateUserStatus(userId, isActive) {
      return await apiRequest(`/admin/users/${userId}/status`, {
        method: "PATCH",
        body: { is_active: isActive },
      });
    },

    async deleteUser(userId) {
      return await apiRequest(`/admin/users/${userId}`, {
        method: "DELETE",
      });
    },

  };

  global.AdminApi = AdminApi;
})(window);
