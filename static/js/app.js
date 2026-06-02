(function () {
  const page = document.body.dataset.page;
  const toastBox = document.getElementById("toast-box");

  function showToast(message, type = "success") {
    if (!toastBox) return;
    toastBox.className = `alert alert-${type}`;
    toastBox.textContent = message;
    toastBox.classList.remove("d-none");
    window.setTimeout(() => toastBox.classList.add("d-none"), 3000);
  }

  async function api(path, options = {}) {
    const auth = window.blogStore.getAuth();
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (auth.access_token) {
      headers.Authorization = `Bearer ${auth.access_token}`;
    }
    const response = await fetch(path, {
      credentials: "same-origin",
      ...options,
      headers,
    });
    const data = await response.json();
    if (response.status === 401 && path !== "/api/v1/user/get_info") {
      window.blogStore.clearAuth();
    }
    return { ok: response.ok, status: response.status, data };
  }

  async function loadCurrentUser() {
    const result = await api("/api/v1/user/get_info");
    const authLinks = document.querySelectorAll(".auth-only");
    const adminLinks = document.querySelectorAll(".admin-only");
    const guestLinks = document.querySelectorAll(".guest-only");
    if (result.ok) {
      authLinks.forEach((node) => node.classList.remove("d-none"));
      guestLinks.forEach((node) => node.classList.add("d-none"));
      if (result.data.data.role === 1) {
        adminLinks.forEach((node) => node.classList.remove("d-none"));
      }
      window.blogStore.setAuth({ ...(window.blogStore.getAuth()), user: result.data.data });
      return result.data.data;
    }
    authLinks.forEach((node) => node.classList.add("d-none"));
    adminLinks.forEach((node) => node.classList.add("d-none"));
    guestLinks.forEach((node) => node.classList.remove("d-none"));
    return null;
  }

  function bindLogout() {
    const button = document.getElementById("logout-btn");
    if (!button) return;
    button.addEventListener("click", async () => {
      await api("/api/v1/user/logout");
      window.blogStore.clearAuth();
      window.location.href = "/";
    });
  }

  function renderPagination(container, pageInfo, onClick) {
    if (!container) return;
    const pageNo = Number(pageInfo.page || 1);
    const pages = Number(pageInfo.pages || 1);
    container.innerHTML = "";

    const status = document.createElement("span");
    status.className = "meta";
    status.textContent = `第 ${pageNo} / ${pages} 页`;
    container.appendChild(status);

    if (pageNo > 1) {
      const prev = document.createElement("button");
      prev.className = "btn btn-outline-secondary btn-sm";
      prev.textContent = "上一页";
      prev.onclick = () => onClick(pageNo - 1);
      container.appendChild(prev);
    }
    if (pageNo < pages) {
      const next = document.createElement("button");
      next.className = "btn btn-outline-secondary btn-sm";
      next.textContent = "下一页";
      next.onclick = () => onClick(pageNo + 1);
      container.appendChild(next);
    }
  }

  function setVisibility(node, visible) {
    if (!node) return;
    node.classList.toggle("d-none", !visible);
  }

  function renderEmptyState(listNode, emptyNode, message) {
    if (listNode) listNode.innerHTML = "";
    if (emptyNode && message) emptyNode.textContent = message;
    setVisibility(emptyNode, true);
  }

  async function initIndex() {
    const articleList = document.getElementById("article-list");
    const categoryList = document.getElementById("category-list");
    const categoryNavList = document.getElementById("category-nav-list");
    const pagination = document.getElementById("article-pagination");
    const form = document.getElementById("article-search-form");
    const loadingState = document.getElementById("article-loading-state");
    const emptyState = document.getElementById("article-empty-state");
    const errorState = document.getElementById("article-error-state");
    const retryButton = document.getElementById("article-retry-btn");
    const summary = document.getElementById("article-summary");
    const clearCategory = document.getElementById("clear-category-filter");
    let keyword = "";
    let categoryId = new URLSearchParams(window.location.search).get("category_id") || "";

    // 渲染单个文章卡片（新浪风格）
    function renderArticleCard(article, likeInfo, favoriteInfo) {
      const card = document.createElement("article");
      card.className = "article-card-new";
      card.innerHTML = `
        <a class="article-card-title" href="/article/${article.id}">${article.title}</a>
        <div class="article-card-summary">${article.content.substring(0, 150)}...</div>
        <div class="article-card-meta">
          <div class="article-card-author">
            <div class="article-card-avatar">${article.username.charAt(0).toUpperCase()}</div>
            <span>${article.username}</span>
          </div>
          <span class="article-card-category">${article.category_name}</span>
          <span>${article.create_time}</span>
        </div>
        <div class="article-card-interactions">
          <div class="interaction-item" data-like-container data-target-type="article" data-target-id="${article.id}">
            <span class="interaction-icon">${likeInfo?.liked ? "❤️" : "🤍"}</span>
            <span>${formatLikeCount(likeInfo?.count || 0)}</span>
          </div>
          <div class="interaction-item" data-favorite-container data-target-type="article" data-target-id="${article.id}">
            <span class="interaction-icon">${favoriteInfo?.favorited ? "⭐" : "☆"}</span>
            <span>${formatFavoriteCount(favoriteInfo?.count || 0)}</span>
          </div>
          <div class="interaction-item">
            <span class="interaction-icon">💬</span>
            <span>评论</span>
          </div>
        </div>
      `;

      // 绑定点赞事件
      const likeItem = card.querySelector("[data-like-container]");
      likeItem.addEventListener("click", async () => {
        const auth = window.blogStore.getAuth();
        if (!auth || !auth.access_token) {
          if (window.confirm("请先登录，点击确定跳转登录页面。")) {
            window.location.href = "/login";
          }
          return;
        }
        const result = await api("/api/v1/like", {
          method: "POST",
          body: JSON.stringify({ target_type: "article", target_id: Number(article.id) }),
        });
        if (result.ok) {
          const data = result.data.data;
          likeItem.querySelector(".interaction-icon").textContent = data.liked ? "❤️" : "🤍";
          likeItem.querySelector("span:last-child").textContent = formatLikeCount(data.count);
        }
      });

      // 绑定收藏事件
      const favoriteItem = card.querySelector("[data-favorite-container]");
      favoriteItem.addEventListener("click", async () => {
        const auth = window.blogStore.getAuth();
        if (!auth || !auth.access_token) {
          if (window.confirm("请先登录，点击确定跳转登录页面。")) {
            window.location.href = "/login";
          }
          return;
        }
        const result = await api("/api/v1/favorite", {
          method: "POST",
          body: JSON.stringify({ target_type: "article", target_id: Number(article.id) }),
        });
        if (result.ok) {
          const data = result.data.data;
          favoriteItem.querySelector(".interaction-icon").textContent = data.favorited ? "⭐" : "☆";
          favoriteItem.querySelector("span:last-child").textContent = formatFavoriteCount(data.count);
        }
      });

      return card;
    }

    // 渲染分类导航
    function renderCategoryNav(categories, activeId) {
      if (!categoryNavList) return;
      categoryNavList.innerHTML = `
        <a class="category-nav-item ${!activeId ? "active" : ""}" href="/" data-category-id="">全部</a>
        ${categories.map((item) => `
          <a class="category-nav-item ${String(item.id) === String(activeId) ? "active" : ""}" href="/?category_id=${item.id}" data-category-id="${item.id}">
            ${item.name}
          </a>
        `).join("")}
      `;
      categoryNavList.addEventListener("click", (event) => {
        const target = event.target.closest("[data-category-id]");
        if (!target) return;
        event.preventDefault();
        categoryId = target.dataset.categoryId;
        // 更新激活状态
        categoryNavList.querySelectorAll(".category-nav-item").forEach((item) => {
          item.classList.toggle("active", item.dataset.categoryId === categoryId);
        });
        loadArticles(1);
      });
    }

    async function loadArticles(pageNo = 1) {
      setVisibility(loadingState, true);
      setVisibility(emptyState, false);
      setVisibility(errorState, false);
      const query = new URLSearchParams({ page: pageNo, page_size: 10 });
      if (keyword) query.set("keyword", keyword);
      if (categoryId) query.set("category_id", categoryId);
      const result = await api(`/api/v1/article/list?${query.toString()}`);
      setVisibility(loadingState, false);
      if (!result.ok) {
        articleList.innerHTML = "";
        summary.textContent = "文章列表加载失败";
        setVisibility(errorState, true);
        return;
      }
      const items = result.data.data.list;
      summary.textContent = `共 ${result.data.data.total} 篇文章${keyword ? `，关键词"${keyword}"` : ""}${categoryId ? "，已按分类筛选" : ""}`;
      if (!items.length) {
        renderEmptyState(articleList, emptyState, "暂无文章，试试切换分类或稍后再来。");
        renderPagination(pagination, { page: 1, pages: 1 }, loadArticles);
        return;
      }

      // 加载点赞和收藏状态
      const articleIds = items.map((a) => a.id);
      const likeStatus = await loadLikeStatus("article", articleIds);
      const favoriteStatus = await loadFavoriteStatus("article", articleIds);

      articleList.innerHTML = "";
      items.forEach((article) => {
        const card = renderArticleCard(
          article,
          likeStatus[article.id] || { liked: false, count: 0 },
          favoriteStatus[article.id] || { favorited: false, count: 0 }
        );
        articleList.appendChild(card);
      });

      renderPagination(pagination, result.data.data, loadArticles);
    }

    const categories = await api("/api/v1/category/list");
    if (categories.ok) {
      renderCategoryNav(categories.data.data, categoryId);
      // 兼容旧版分类列表
      if (categoryList) {
        categoryList.innerHTML = categories.data.data.map((item) => `
          <button class="list-group-item list-group-item-action d-flex justify-content-between align-items-center" data-category-id="${item.id}">
            <span>${item.name}</span><span class="badge text-bg-secondary">${item.article_count}</span>
          </button>
        `).join("");
        categoryList.addEventListener("click", (event) => {
          const target = event.target.closest("[data-category-id]");
          if (!target) return;
          categoryId = target.dataset.categoryId;
          loadArticles(1);
        });
      }
    }
    if (clearCategory) {
      clearCategory.addEventListener("click", (event) => {
        event.preventDefault();
        categoryId = "";
        if (categoryNavList) {
          categoryNavList.querySelectorAll(".category-nav-item").forEach((item) => {
            item.classList.toggle("active", item.dataset.categoryId === "");
          });
        }
        loadArticles(1);
      });
    }
    if (form) {
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        keyword = new FormData(form).get("keyword");
        loadArticles(1);
      });
    }
    if (retryButton) retryButton.addEventListener("click", () => loadArticles(1));
    await loadArticles(1);
  }

  async function initArticleDetail(currentUser) {
    const detailNode = document.getElementById("article-detail");
    const articleId = detailNode.dataset.articleId;
    const commentList = document.getElementById("comment-list");
    const commentPagination = document.getElementById("comment-pagination");
    const commentForm = document.getElementById("comment-form");
    const commentSubmitButton = document.getElementById("comment-submit-btn");
    const commentLoading = document.getElementById("comment-loading-state");
    const commentEmpty = document.getElementById("comment-empty-state");
    const commentError = document.getElementById("comment-error-state");
    const commentRetry = document.getElementById("comment-retry-btn");

    async function loadArticle() {
      const result = await api(`/api/v1/article/detail?article_id=${articleId}`);
      if (!result.ok) {
        detailNode.innerHTML = `<div class="alert alert-danger">${result.data.message}<button class="btn btn-sm btn-outline-danger ms-2" id="article-detail-retry" type="button">重新加载</button></div>`;
        const retry = document.getElementById("article-detail-retry");
        if (retry) retry.onclick = loadArticle;
        return;
      }
      const article = result.data.data;
      const canEdit = currentUser && (currentUser.role === 1 || currentUser.id === article.user_id);

      // 获取点赞状态
      const likeResult = await api(`/api/v1/like/status?target_type=article&target_id=${articleId}`);
      const likeData = likeResult.ok ? likeResult.data.data : { liked: false, count: 0 };

      detailNode.innerHTML = `
        <div class="card shadow-sm">
          <div class="card-body">
            <div class="d-flex flex-wrap gap-2 mb-3">
              <span class="meta-chip">${article.category_name}</span>
              <span class="meta">${article.username}</span>
              <span class="meta">${article.create_time}</span>
            </div>
            <h1 class="h2">${article.title}</h1>
            <div class="mb-3" style="white-space: pre-wrap">${article.content}</div>
            <div class="d-flex flex-wrap align-items-center gap-3 mb-3 py-2 border-top border-bottom">
              <div class="like-container" data-target-type="article" data-target-id="${article.id}">
                <button class="like-btn ${likeData.liked ? "liked" : ""}" type="button" id="article-like-btn">
                  <span class="like-icon">${likeData.liked ? "❤️" : "🤍"}</span>
                  <span class="like-count">${formatLikeCount(likeData.count)}</span>
                  <span class="ms-1">点赞</span>
                </button>
              </div>
            </div>
            ${canEdit ? `<div class="d-flex gap-2">
              <a class="btn btn-outline-primary btn-sm" href="/article/${article.id}/edit">编辑</a>
              <button class="btn btn-outline-danger btn-sm" id="delete-article-btn">删除</button>
            </div>` : ""}
          </div>
        </div>
      `;

      // 绑定点赞按钮事件
      const likeButton = document.getElementById("article-like-btn");
      if (likeButton) {
        likeButton.addEventListener("click", async () => {
          if (!currentUser) {
            if (window.confirm("请先登录，点击确定跳转登录页面。")) {
              window.location.href = "/login";
            }
            return;
          }
          likeButton.disabled = true;
          const result = await api("/api/v1/like", {
            method: "POST",
            body: JSON.stringify({ target_type: "article", target_id: Number(articleId) }),
          });
          likeButton.disabled = false;
          if (!result.ok) {
            showToast(result.data.message || "操作失败，请重试", "danger");
            return;
          }
          const data = result.data.data;
          likeButton.className = `like-btn ${data.liked ? "liked" : ""}`;
          likeButton.querySelector(".like-icon").textContent = data.liked ? "❤️" : "🤍";
          likeButton.querySelector(".like-count").textContent = formatLikeCount(data.count);
        });
      }

      const deleteButton = document.getElementById("delete-article-btn");
      if (deleteButton) {
        deleteButton.onclick = async () => {
          if (!window.confirm("确定要删除这篇文章吗？删除后无法恢复")) return;
          const removed = await api("/api/v1/article/delete", {
            method: "POST",
            body: JSON.stringify({ article_id: Number(articleId) }),
          });
          showToast(removed.data.message, removed.ok ? "success" : "danger");
          if (removed.ok) window.location.href = "/";
        };
      }
    }

    async function loadComments(pageNo = 1) {
      setVisibility(commentLoading, true);
      setVisibility(commentEmpty, false);
      setVisibility(commentError, false);
      const comments = await api(`/api/v1/comment/list?article_id=${articleId}&page=${pageNo}&page_size=10`);
      setVisibility(commentLoading, false);
      if (!comments.ok) {
        commentList.innerHTML = "";
        setVisibility(commentError, true);
        return;
      }
      const items = comments.data.data.list;
      if (!items.length) {
        renderEmptyState(commentList, commentEmpty, "还没有评论，欢迎发表第一条评论。");
        renderPagination(commentPagination, { page: 1, pages: 1 }, loadComments);
        return;
      }

      // 加载评论点赞状态
      const commentIds = items.map((c) => c.id);
      const likeStatus = await loadLikeStatus("comment", commentIds);

      commentList.innerHTML = items.map((comment) => {
        // 处理头像显示
        const avatarHtml = comment.avatar_url
          ? `<img src="${comment.avatar_url}" alt="头像" class="comment-avatar">`
          : `<span class="comment-avatar-placeholder">${comment.username.charAt(0).toUpperCase()}</span>`;
        // 是否显示删除按钮（管理员或评论所属用户）
        const canDelete = currentUser && (currentUser.role === 1 || (comment.user_id && currentUser.id === comment.user_id));

        return `
          <div class="card shadow-sm comment-card">
            <div class="card-body">
              <div class="comment-header">
                <div class="comment-user">
                  ${avatarHtml}
                  <span class="comment-username">${comment.username}</span>
                </div>
                <span class="comment-time">${comment.create_time}</span>
              </div>
              <p class="comment-content">${comment.content}</p>
              <div class="comment-actions">
                <div class="like-container" data-target-type="comment" data-target-id="${comment.id}">
                  <button class="like-btn like-comment ${likeStatus[comment.id]?.liked ? "liked" : ""}" type="button">
                    <span class="like-icon">${likeStatus[comment.id]?.liked ? "❤️" : "🤍"}</span>
                    <span class="like-count">${formatLikeCount(likeStatus[comment.id]?.count || 0)}</span>
                  </button>
                </div>
                ${canDelete ? `<button class="btn btn-link text-danger px-0 comment-delete-btn" data-comment-id="${comment.id}">删除</button>` : ""}
              </div>
            </div>
          </div>
        `;
      }).join("");

      // 绑定评论点赞事件
      commentList.querySelectorAll(".like-container").forEach((container) => {
        const button = container.querySelector(".like-btn");
        const targetType = container.dataset.targetType;
        const targetId = container.dataset.targetId;
        button.addEventListener("click", async () => {
          if (!currentUser) {
            if (window.confirm("请先登录，点击确定跳转登录页面。")) {
              window.location.href = "/login";
            }
            return;
          }
          button.disabled = true;
          const result = await api("/api/v1/like", {
            method: "POST",
            body: JSON.stringify({ target_type: targetType, target_id: Number(targetId) }),
          });
          button.disabled = false;
          if (!result.ok) {
            showToast(result.data.message || "操作失败，请重试", "danger");
            return;
          }
          const data = result.data.data;
          button.className = `like-btn like-comment ${data.liked ? "liked" : ""}`;
          button.querySelector(".like-icon").textContent = data.liked ? "❤️" : "🤍";
          button.querySelector(".like-count").textContent = formatLikeCount(data.count);
        });
      });

      renderPagination(commentPagination, comments.data.data, loadComments);
    }
    // 评论提交逻辑
    const anonymousNameRow = document.getElementById("anonymous-name-row");
    const anonymousNameInput = document.getElementById("anonymous-name");

    // 根据登录状态显示/隐藏匿名用户名输入框
    if (currentUser) {
      anonymousNameRow.classList.add("d-none");
    } else {
      anonymousNameRow.classList.remove("d-none");
    }

    if (commentForm) {
      commentForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const content = document.getElementById("comment-content").value.trim();

        if (!content) {
          showToast("请输入评论内容", "warning");
          return;
        }

        commentSubmitButton.disabled = true;
        commentSubmitButton.textContent = "正在提交...";

        const payload = {
          article_id: Number(articleId),
          content: content,
        };

        // 未登录时添加匿名用户名
        if (!currentUser && anonymousNameInput.value.trim()) {
          payload.anonymous_name = anonymousNameInput.value.trim();
        }

        const posted = await api("/api/v1/comment/publish", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        commentSubmitButton.disabled = false;
        commentSubmitButton.textContent = "发表评论";

        if (posted.ok) {
          // 根据是否需要审核显示不同提示
          if (posted.data.data.pending) {
            showToast("评论已提交，需等待管理员审核后显示", "warning");
          } else {
            showToast("评论发表成功", "success");
          }
          document.getElementById("comment-content").value = "";
          if (anonymousNameInput) anonymousNameInput.value = "";
          loadComments(1);
        } else {
          showToast(posted.data.message || "评论发表失败", "danger");
        }
      });
    }
    if (commentRetry) commentRetry.addEventListener("click", () => loadComments(1));
    commentList.addEventListener("click", async (event) => {
      const target = event.target.closest(".comment-delete-btn");
      if (!target) return;
      if (!window.confirm("确定要删除这条评论吗？删除后无法恢复")) return;
      const removed = await api("/api/v1/comment/delete", {
        method: "POST",
        body: JSON.stringify({ comment_id: Number(target.dataset.commentId) }),
      });
      showToast(removed.data.message, removed.ok ? "success" : "danger");
      if (removed.ok) loadComments(1);
    });
    await loadArticle();
    await loadComments(1);
  }

  function bindAuthForms() {
    const registerForm = document.getElementById("register-form");
    if (registerForm) {
      registerForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = Object.fromEntries(new FormData(registerForm).entries());
        const result = await api("/api/v1/user/register", { method: "POST", body: JSON.stringify(payload) });
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) window.location.href = "/login";
      });
    }

    const loginForm = document.getElementById("login-form");
    if (loginForm) {
      loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const formData = new FormData(loginForm);
        const username = formData.get("username") || "";
        const password = formData.get("password") || "";

        // 前端验证：未输入时的提示
        if (!username.trim()) {
          showToast("用户名不能为空", "warning");
          return;
        }
        if (!password.trim()) {
          showToast("密码不能为空", "warning");
          return;
        }

        const payload = Object.fromEntries(formData.entries());
        payload.remember_me = !!payload.remember_me;
        const result = await api("/api/v1/user/login", { method: "POST", body: JSON.stringify(payload) });
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) {
          window.blogStore.setAuth(result.data.data);
          // admin用户跳后台，普通用户跳个人中心
          if (result.data.data.role === 1) {
            window.location.href = "/admin";
          } else {
            window.location.href = "/profile";
          }
        }
      });
    }

    const changePasswordForm = document.getElementById("change-password-form");
    if (changePasswordForm) {
      changePasswordForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = Object.fromEntries(new FormData(changePasswordForm).entries());
        const result = await api("/api/v1/user/change_password", { method: "POST", body: JSON.stringify(payload) });
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) {
          window.blogStore.clearAuth();
          window.location.href = "/login";
        }
      });
    }
  }

  // ============ 点赞功能 ============

  function formatLikeCount(count) {
    if (count < 1000) return String(count);
    return (count / 1000).toFixed(1).replace(/\.0$/, "") + "k";
  }

  function createLikeButton(targetType, targetId, liked, count) {
    const container = document.createElement("div");
    container.className = "like-container";
    container.dataset.targetType = targetType;
    container.dataset.targetId = targetId;

    const button = document.createElement("button");
    button.className = `like-btn ${liked ? "liked" : ""}`;
    button.type = "button";
    button.innerHTML = `
      <span class="like-icon">${liked ? "❤️" : "🤍"}</span>
      <span class="like-count">${formatLikeCount(count)}</span>
    `;

    button.addEventListener("click", async () => {
      const auth = window.blogStore.getAuth();
      if (!auth || !auth.access_token) {
        if (window.confirm("请先登录，点击确定跳转登录页面。")) {
          window.location.href = "/login";
        }
        return;
      }

      button.disabled = true;
      const result = await api("/api/v1/like", {
        method: "POST",
        body: JSON.stringify({ target_type: targetType, target_id: Number(targetId) }),
      });
      button.disabled = false;

      if (!result.ok) {
        showToast(result.data.message || "操作失败，请重试", "danger");
        return;
      }

      const data = result.data.data;
      button.className = `like-btn ${data.liked ? "liked" : ""}`;
      button.querySelector(".like-icon").textContent = data.liked ? "❤️" : "🤍";
      button.querySelector(".like-count").textContent = formatLikeCount(data.count);
    });

    container.appendChild(button);
    return container;
  }

  async function loadLikeStatus(targetType, targetIds) {
    if (!targetIds.length) return {};
    const idsStr = targetIds.join(",");
    const result = await api(`/api/v1/like/batch?target_type=${targetType}&target_ids=${idsStr}`);
    return result.ok ? result.data.data : {};
  }

  // ============ 收藏功能 ============

  function formatFavoriteCount(count) {
    if (count < 1000) return String(count);
    return (count / 1000).toFixed(1).replace(/\.0$/, "") + "k";
  }

  function createFavoriteButton(targetType, targetId, favorited, count) {
    const container = document.createElement("div");
    container.className = "favorite-container";
    container.dataset.targetType = targetType;
    container.dataset.targetId = targetId;

    const button = document.createElement("button");
    button.className = `favorite-btn ${favorited ? "favorited" : ""}`;
    button.type = "button";
    button.innerHTML = `
      <span class="favorite-icon">${favorited ? "⭐" : "☆"}</span>
      <span class="favorite-count">${formatFavoriteCount(count)}</span>
    `;

    button.addEventListener("click", async () => {
      const auth = window.blogStore.getAuth();
      if (!auth || !auth.access_token) {
        if (window.confirm("请先登录，点击确定跳转登录页面。")) {
          window.location.href = "/login";
        }
        return;
      }

      button.disabled = true;
      const result = await api("/api/v1/favorite", {
        method: "POST",
        body: JSON.stringify({ target_type: targetType, target_id: Number(targetId) }),
      });
      button.disabled = false;

      if (!result.ok) {
        showToast(result.data.message || "操作失败，请重试", "danger");
        return;
      }

      const data = result.data.data;
      button.className = `favorite-btn ${data.favorited ? "favorited" : ""}`;
      button.querySelector(".favorite-icon").textContent = data.favorited ? "⭐" : "☆";
      button.querySelector(".favorite-count").textContent = formatFavoriteCount(data.count);
    });

    container.appendChild(button);
    return container;
  }

  async function loadFavoriteStatus(targetType, targetIds) {
    if (!targetIds.length) return {};
    const idsStr = targetIds.join(",");
    const result = await api(`/api/v1/favorite/batch?target_type=${targetType}&target_ids=${idsStr}`);
    return result.ok ? result.data.data : {};
  }

  async function initProfile() {
    const result = await api("/api/v1/user/get_info");
    const node = document.getElementById("profile-info");
    const avatarUrl = result.data.data.avatar_url;
    const username = result.data.data.username;

    node.innerHTML = `
      <div class="avatar-upload-container mb-4">
        <div class="avatar-preview avatar-large" id="avatar-preview" title="点击更换头像">
          ${avatarUrl
            ? `<img src="${avatarUrl}" alt="头像" id="avatar-img">`
            : `<span class="avatar-placeholder" id="avatar-placeholder">${username.charAt(0).toUpperCase()}</span>`
          }
          <div class="avatar-overlay"><span class="avatar-overlay-text">更换头像</span></div>
        </div>
        <input type="file" id="avatar-input" class="avatar-upload-input" accept="image/jpeg,image/png,image/gif,image/webp">
        <button type="button" class="avatar-upload-btn" id="avatar-upload-btn">选择图片</button>
      </div>
      <dt class="col-sm-3">用户名</dt><dd class="col-sm-9">${username}</dd>
      <dt class="col-sm-3">权限</dt><dd class="col-sm-9">${result.data.data.role === 1 ? "管理员" : "普通用户"}</dd>
      <dt class="col-sm-3">状态</dt><dd class="col-sm-9">${result.data.data.status === 1 ? "已禁用" : "正常"}</dd>
    `;

    // 绑定头像上传事件
    const avatarPreview = document.getElementById("avatar-preview");
    const avatarInput = document.getElementById("avatar-input");
    const avatarUploadBtn = document.getElementById("avatar-upload-btn");

    avatarPreview.addEventListener("click", () => avatarInput.click());
    avatarUploadBtn.addEventListener("click", () => avatarInput.click());

    avatarInput.addEventListener("change", async (event) => {
      const file = event.target.files[0];
      if (!file) return;

      // 验证文件类型
      const allowedTypes = ["image/jpeg", "image/png", "image/gif", "image/webp"];
      if (!allowedTypes.includes(file.type)) {
        showToast("仅支持 JPG、PNG、GIF、WEBP 格式的图片", "danger");
        return;
      }

      // 验证文件大小 (2MB)
      if (file.size > 2 * 1024 * 1024) {
        showToast("图片大小不能超过 2MB", "danger");
        return;
      }

      // 预览图片
      const reader = new FileReader();
      reader.onload = (e) => {
        const preview = document.getElementById("avatar-preview");
        const placeholder = document.getElementById("avatar-placeholder");
        const existingImg = document.getElementById("avatar-img");

        if (existingImg) {
          existingImg.src = e.target.result;
        } else {
          if (placeholder) placeholder.remove();
          const img = document.createElement("img");
          img.src = e.target.result;
          img.alt = "头像";
          img.id = "avatar-img";
          preview.insertBefore(img, preview.firstChild);
        }
      };
      reader.readAsDataURL(file);

      // 上传图片
      const formData = new FormData();
      formData.append("avatar", file);

      avatarUploadBtn.disabled = true;
      avatarUploadBtn.textContent = "上传中...";

      try {
        const auth = window.blogStore.getAuth();
        const response = await fetch("/api/v1/user/avatar", {
          method: "POST",
          headers: {
            Authorization: `Bearer ${auth.access_token}`,
          },
          body: formData,
        });
        const data = await response.json();

        if (response.ok) {
          showToast("头像上传成功", "success");
          // 更新头像显示
          const img = document.getElementById("avatar-img");
          if (img && data.data.avatar_url) {
            img.src = data.data.avatar_url + "?t=" + Date.now();
          }
        } else {
          showToast(data.message || "上传失败", "danger");
        }
      } catch (error) {
        showToast("上传失败，请重试", "danger");
      } finally {
        avatarUploadBtn.disabled = false;
        avatarUploadBtn.textContent = "选择图片";
        avatarInput.value = "";
      }
    });
  }

  async function initProfileRedesign() {
    const container = document.getElementById("profile-container");
    if (!container) return;

    // 获取用户信息
    const userResult = await api("/api/v1/user/get_info");
    if (!userResult.ok) {
      container.innerHTML = '<div class="alert alert-danger">加载用户信息失败</div>';
      return;
    }

    const user = userResult.data.data;
    const avatarUrl = user.avatar_url;
    const username = user.username;

    // 获取统计数据
    const [articlesResult, commentsResult, favoritesResult] = await Promise.all([
      api("/api/v1/user/articles?page=1&page_size=1"),
      api("/api/v1/user/comments?page=1&page_size=1"),
      api("/api/v1/favorite/my?page=1&page_size=1"),
    ]);

    const articleCount = articlesResult.ok ? articlesResult.data.data.total : 0;
    const commentCount = commentsResult.ok ? commentsResult.data.data.total : 0;
    const favoriteCount = favoritesResult.ok ? favoritesResult.data.data.total : 0;

    // 渲染页面结构
    container.innerHTML = `
      <div class="profile-user-card">
        <div class="profile-avatar-section">
          <div class="profile-avatar" id="profile-avatar" title="点击更换头像">
            ${avatarUrl
              ? `<img src="${avatarUrl}" alt="头像" id="avatar-img">`
              : `<span id="avatar-placeholder">${username.charAt(0).toUpperCase()}</span>`
            }
          </div>
          <input type="file" id="avatar-input" class="avatar-upload-input" accept="image/jpeg,image/png,image/gif,image/webp">
        </div>
        <div class="profile-info-section">
          <div class="profile-username">${username}</div>
          <div class="profile-meta">
            <span class="profile-meta-item">👤 ${user.role === 1 ? "管理员" : "普通用户"}</span>
            <span class="profile-meta-item">${user.status === 1 ? "🔒 已禁用" : "✓ 正常"}</span>
          </div>
          <div class="profile-actions">
            <a href="/change_password" class="profile-btn profile-btn-secondary">修改密码</a>
          </div>
        </div>
      </div>

      <div class="profile-stats">
        <div class="profile-stat-item">
          <div class="profile-stat-number">${articleCount}</div>
          <div class="profile-stat-label">文章</div>
        </div>
        <div class="profile-stat-item">
          <div class="profile-stat-number">${commentCount}</div>
          <div class="profile-stat-label">评论</div>
        </div>
        <div class="profile-stat-item">
          <div class="profile-stat-number">${favoriteCount}</div>
          <div class="profile-stat-label">收藏</div>
        </div>
      </div>

      <div class="profile-tabs">
        <div class="profile-tab-list">
          <button class="profile-tab active" data-tab="articles">我的文章</button>
          <button class="profile-tab" data-tab="comments">我的评论</button>
          <button class="profile-tab" data-tab="favorites">我的收藏</button>
        </div>
      </div>

      <div class="profile-content" id="profile-content">
        <!-- 内容由 JS 动态加载 -->
      </div>
    `;

    // 绑定头像上传
    const avatarPreview = document.getElementById("profile-avatar");
    const avatarInput = document.getElementById("avatar-input");

    avatarPreview.addEventListener("click", () => avatarInput.click());

    avatarInput.addEventListener("change", async (event) => {
      const file = event.target.files[0];
      if (!file) return;

      const allowedTypes = ["image/jpeg", "image/png", "image/gif", "image/webp"];
      if (!allowedTypes.includes(file.type)) {
        showToast("仅支持 JPG、PNG、GIF、WEBP 格式", "danger");
        return;
      }

      if (file.size > 2 * 1024 * 1024) {
        showToast("图片大小不能超过 2MB", "danger");
        return;
      }

      const formData = new FormData();
      formData.append("avatar", file);

      try {
        const auth = window.blogStore.getAuth();
        const response = await fetch("/api/v1/user/avatar", {
          method: "POST",
          headers: { Authorization: `Bearer ${auth.access_token}` },
          body: formData,
        });
        const data = await response.json();

        if (response.ok) {
          showToast("头像上传成功", "success");
          const img = document.getElementById("avatar-img");
          const placeholder = document.getElementById("avatar-placeholder");
          if (img) {
            img.src = data.data.avatar_url + "?t=" + Date.now();
          } else if (placeholder) {
            placeholder.remove();
            const newImg = document.createElement("img");
            newImg.src = data.data.avatar_url + "?t=" + Date.now();
            newImg.alt = "头像";
            newImg.id = "avatar-img";
            avatarPreview.insertBefore(newImg, avatarPreview.firstChild);
          }
        } else {
          showToast(data.message || "上传失败", "danger");
        }
      } catch (error) {
        showToast("上传失败，请重试", "danger");
      }
      avatarInput.value = "";
    });

    // 标签切换
    let currentTab = "articles";
    const tabs = container.querySelectorAll(".profile-tab");
    const contentArea = document.getElementById("profile-content");

    async function switchProfileTab(tabName) {
      currentTab = tabName;
      tabs.forEach((tab) => {
        tab.classList.toggle("active", tab.dataset.tab === tabName);
      });

      contentArea.innerHTML = '<div class="text-center py-4">加载中...</div>';

      if (tabName === "articles") {
        await loadUserArticles();
      } else if (tabName === "comments") {
        await loadUserComments();
      } else if (tabName === "favorites") {
        await loadUserFavorites();
      }
    }

    async function loadUserArticles(page = 1) {
      const result = await api(`/api/v1/user/articles?page=${page}&page_size=10`);
      if (!result.ok) {
        contentArea.innerHTML = '<div class="alert alert-danger">加载失败</div>';
        return;
      }

      const data = result.data.data;
      if (!data.list.length) {
        contentArea.innerHTML = '<div class="profile-empty"><div class="profile-empty-icon">📝</div><div>暂无文章</div></div>';
        return;
      }

      contentArea.innerHTML = `
        <div class="profile-content-header">
          <span class="profile-content-title">我的文章</span>
          <span class="meta">共 ${data.total} 篇</span>
        </div>
        ${data.list.map((item) => `
          <div class="profile-list-item">
            <div>
              <a class="profile-list-title" href="/article/${item.id}">${item.title}</a>
              <div class="profile-list-meta">${item.category_name} · ${item.create_time}</div>
            </div>
            <div class="profile-list-actions">
              <a href="/article/${item.id}/edit" class="profile-list-btn btn btn-outline-primary">编辑</a>
            </div>
          </div>
        `).join("")}
      `;
    }

    async function loadUserComments(page = 1) {
      const result = await api(`/api/v1/user/comments?page=${page}&page_size=10`);
      if (!result.ok) {
        contentArea.innerHTML = '<div class="alert alert-danger">加载失败</div>';
        return;
      }

      const data = result.data.data;
      if (!data.list.length) {
        contentArea.innerHTML = '<div class="profile-empty"><div class="profile-empty-icon">💬</div><div>暂无评论</div></div>';
        return;
      }

      contentArea.innerHTML = `
        <div class="profile-content-header">
          <span class="profile-content-title">我的评论</span>
          <span class="meta">共 ${data.total} 条</span>
        </div>
        ${data.list.map((item) => `
          <div class="profile-list-item">
            <div>
              <div class="profile-list-title">${item.content}</div>
              <div class="profile-list-meta">评论: <a href="/article/${item.article_id}">${item.article_title}</a> · ${item.create_time}</div>
            </div>
          </div>
        `).join("")}
      `;
    }

    async function loadUserFavorites(page = 1) {
      const result = await api(`/api/v1/favorite/my?page=${page}&page_size=10`);
      if (!result.ok) {
        contentArea.innerHTML = '<div class="alert alert-danger">加载失败</div>';
        return;
      }

      const data = result.data.data;
      if (!data.list.length) {
        contentArea.innerHTML = '<div class="profile-empty"><div class="profile-empty-icon">⭐</div><div>暂无收藏</div></div>';
        return;
      }

      contentArea.innerHTML = `
        <div class="profile-content-header">
          <span class="profile-content-title">我的收藏</span>
          <span class="meta">共 ${data.total} 篇</span>
        </div>
        ${data.list.map((item) => `
          <div class="profile-list-item">
            <div>
              <a class="profile-list-title" href="/article/${item.id}">${item.title}</a>
              <div class="profile-list-meta">${item.category_name} · ${item.create_time}</div>
            </div>
          </div>
        `).join("")}
      `;
    }

    tabs.forEach((tab) => {
      tab.addEventListener("click", () => switchProfileTab(tab.dataset.tab));
    });

    // 加载默认标签
    await switchProfileTab("articles");
  }

  async function initProfile() {
    // 检查是否使用新版个人中心
    if (document.getElementById("profile-container")) {
      await initProfileRedesign();
      return;
    }

    // 兼容旧版
    const result = await api("/api/v1/user/get_info");
    const node = document.getElementById("profile-info");
    if (!node) return;

    const avatarUrl = result.data.data.avatar_url;
    const username = result.data.data.username;

    node.innerHTML = `
      <div class="avatar-upload-container mb-4">
        <div class="avatar-preview avatar-large" id="avatar-preview" title="点击更换头像">
          ${avatarUrl
            ? `<img src="${avatarUrl}" alt="头像" id="avatar-img">`
            : `<span class="avatar-placeholder" id="avatar-placeholder">${username.charAt(0).toUpperCase()}</span>`
          }
          <div class="avatar-overlay"><span class="avatar-overlay-text">更换头像</span></div>
        </div>
        <input type="file" id="avatar-input" class="avatar-upload-input" accept="image/jpeg,image/png,image/gif,image/webp">
        <button type="button" class="avatar-upload-btn" id="avatar-upload-btn">选择图片</button>
      </div>
      <dt class="col-sm-3">用户名</dt><dd class="col-sm-9">${username}</dd>
      <dt class="col-sm-3">权限</dt><dd class="col-sm-9">${result.data.data.role === 1 ? "管理员" : "普通用户"}</dd>
      <dt class="col-sm-3">状态</dt><dd class="col-sm-9">${result.data.data.status === 1 ? "已禁用" : "正常"}</dd>
    `;

    const avatarPreview = document.getElementById("avatar-preview");
    const avatarInput = document.getElementById("avatar-input");
    const avatarUploadBtn = document.getElementById("avatar-upload-btn");

    if (avatarPreview) avatarPreview.addEventListener("click", () => avatarInput.click());
    if (avatarUploadBtn) avatarUploadBtn.addEventListener("click", () => avatarInput.click());
  }

  async function initPublish() {
    const categories = await api("/api/v1/category/list");
    const form = document.getElementById("article-form");
    const select = document.getElementById("article-category");
    const currentId = form.dataset.articleId;
    select.innerHTML = `<option value="">请选择分类</option>` + categories.data.data.map((item) => `
      <option value="${item.id}" ${String(item.id) === String(form.dataset.categoryId) ? "selected" : ""}>${item.name}</option>
    `).join("");
    if (currentId && form.dataset.editMode === "1" && window.location.pathname.includes("/edit")) {
      const detail = await api(`/api/v1/article/detail?article_id=${currentId}`);
      select.value = detail.data.data.category_id;
    }
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const payload = Object.fromEntries(new FormData(form).entries());
      payload.category_id = Number(payload.category_id);
      if (form.dataset.editMode === "1") {
        payload.article_id = Number(form.dataset.articleId);
      }
      const path = form.dataset.editMode === "1" ? "/api/v1/article/edit" : "/api/v1/article/publish";
      const result = await api(path, { method: "POST", body: JSON.stringify(payload) });
      showToast(result.data.message, result.ok ? "success" : "danger");
      if (result.ok) {
        const articleId = result.data.data.article_id || form.dataset.articleId;
        window.location.href = `/article/${articleId}`;
      }
    });
  }

  function renderTable(containerId, headers, rows, emptyMessage = "暂无数据") {
    const container = document.getElementById(containerId);
    if (!container) return;
    const head = headers.map((item) => `<th>${item}</th>`).join("");
    const body = rows.length
      ? rows.map((row) => `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`).join("")
      : `<tr><td colspan="${headers.length}" class="text-center text-secondary py-4">${emptyMessage}</td></tr>`;
    container.innerHTML = `<div class="table-shell"><table class="table table-hover align-middle"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
  }

  function readQueryForm(form) {
    return Object.fromEntries(
      [...new FormData(form).entries()]
        .map(([key, value]) => [key, String(value).trim()])
        .filter(([, value]) => value !== "")
    );
  }

  function encodeText(value) {
    return encodeURIComponent(String(value || ""));
  }

  function decodeText(value) {
    return decodeURIComponent(String(value || ""));
  }

  function setSummaryText(node, text) {
    if (node) node.textContent = text;
  }

  function clearNode(node) {
    if (node) node.innerHTML = "";
  }

  function toggleWorkflowState({ loadingNode, emptyNode, errorNode }, current) {
    setVisibility(loadingNode, current === "loading");
    setVisibility(emptyNode, current === "empty");
    setVisibility(errorNode, current === "error");
  }

  async function initAdminListWorkflow(config) {
    const form = config.formId ? document.getElementById(config.formId) : null;
    const summaryNode = document.getElementById(config.summaryId);
    const tableNode = document.getElementById(config.tableId);
    const paginationNode = document.getElementById(config.paginationId);
    const loadingNode = document.getElementById(config.loadingId);
    const emptyNode = document.getElementById(config.emptyId);
    const errorNode = document.getElementById(config.errorId);
    const retryButton = config.retryId ? document.getElementById(config.retryId) : null;
    const resetButton = config.resetId ? document.getElementById(config.resetId) : null;
    const stateNodes = { loadingNode, emptyNode, errorNode };
    let filters = { ...(config.initialFilters || {}) };

    async function load(pageNo = 1) {
      toggleWorkflowState(stateNodes, "loading");
      const query = new URLSearchParams({ page: pageNo, page_size: config.pageSize, ...filters });
      const result = await api(`${config.path}?${query.toString()}`);
      if (!result.ok) {
        clearNode(tableNode);
        clearNode(paginationNode);
        setSummaryText(summaryNode, result.data.message || config.errorSummary);
        toggleWorkflowState(stateNodes, "error");
        return;
      }
      const data = result.data.data;
      setSummaryText(summaryNode, config.buildSummary(data, filters));
      if (!data.list.length) {
        renderEmptyState(tableNode, emptyNode, config.emptyMessage);
        clearNode(paginationNode);
        toggleWorkflowState(stateNodes, "empty");
        return;
      }
      toggleWorkflowState(stateNodes, "ready");
      renderTable(config.tableId, config.headers, config.buildRows(data.list), config.emptyMessage);
      renderPagination(paginationNode, data, load);
    }

    if (form) {
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        filters = { ...(config.initialFilters || {}), ...readQueryForm(form) };
        load(1);
      });
    }
    if (resetButton && form) {
      resetButton.addEventListener("click", (event) => {
        event.preventDefault();
        form.reset();
        filters = { ...(config.initialFilters || {}) };
        load(1);
      });
    }
    if (retryButton) retryButton.addEventListener("click", () => load(1));

    return { load, tableNode };
  }

  async function initAdmin() {
    if (page === "admin-index") {
      const result = await api("/api/v1/admin/dashboard");
      const cards = document.getElementById("dashboard-cards");
      const labels = {
        user_count: "用户总数",
        article_count: "文章总数",
        category_count: "分类总数",
        comment_count: "评论总数",
      };
      cards.innerHTML = Object.entries(result.data.data).map(([key, value]) => `
        <div class="col-sm-6 col-lg-3">
          <div class="card shadow-sm"><div class="card-body"><div class="meta">${labels[key] || key}</div><div class="display-6">${value}</div></div></div>
        </div>
      `).join("");
      return;
    }

    if (page === "admin-articles") {
      const workflow = await initAdminListWorkflow({
        path: "/api/v1/admin/article/list",
        formId: "admin-article-search",
        summaryId: "admin-article-summary",
        tableId: "admin-article-table",
        paginationId: "admin-article-pagination",
        loadingId: "admin-article-loading-state",
        emptyId: "admin-article-empty-state",
        errorId: "admin-article-error-state",
        retryId: "admin-article-retry-btn",
        pageSize: 10,
        emptyMessage: "当前筛选条件下暂无文章。",
        errorSummary: "文章列表加载失败",
        headers: ["标题", "作者", "分类", "发布时间", "操作"],
        buildSummary: (data, filters) => `共 ${data.total} 篇文章${filters.keyword ? `，关键词"${filters.keyword}"` : ""}`,
        buildRows: (items) => items.map((item) => [
          `<a class="text-decoration-none" href="/article/${item.id}">${item.title}</a>`,
          item.username,
          item.category_name,
          item.create_time,
          `<div class="d-flex gap-2">
            <a class="btn btn-sm btn-outline-primary" href="/article/${item.id}/edit">编辑</a>
            <button class="btn btn-sm btn-outline-danger" type="button" data-delete-article="${item.id}">删除</button>
          </div>`,
        ]),
      });
      workflow.tableNode.addEventListener("click", async (event) => {
        const target = event.target.closest("[data-delete-article]");
        if (!target || !window.confirm("确定要删除这篇文章吗？删除后无法恢复。")) return;
        const result = await api("/api/v1/article/delete", {
          method: "POST",
          body: JSON.stringify({ article_id: Number(target.dataset.deleteArticle) }),
        });
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) await workflow.load(1);
      });
      await workflow.load(1);
      return;
    }

    if (page === "admin-users") {
      const workflow = await initAdminListWorkflow({
        path: "/api/v1/admin/user/list",
        formId: "admin-user-search",
        summaryId: "admin-user-summary",
        tableId: "admin-user-table",
        paginationId: "admin-user-pagination",
        loadingId: "admin-user-loading-state",
        emptyId: "admin-user-empty-state",
        errorId: "admin-user-error-state",
        retryId: "admin-user-retry-btn",
        pageSize: 10,
        emptyMessage: "当前筛选条件下暂无用户。",
        errorSummary: "用户列表加载失败",
        headers: ["用户名", "注册时间", "权限", "状态", "操作"],
        buildSummary: (data, filters) => `共 ${data.total} 位用户${filters.keyword ? `，关键词"${filters.keyword}"` : ""}`,
        buildRows: (items) => items.map((item) => [
          item.username,
          item.create_time,
          item.role === 1 ? "管理员" : "普通用户",
          item.status === 1 ? "已禁用" : "正常",
          item.status === 1
            ? '<span class="text-secondary">已禁用</span>'
            : `<button class="btn btn-sm btn-outline-danger" type="button" data-disable-user="${item.id}">禁用</button>`,
        ]),
      });
      workflow.tableNode.addEventListener("click", async (event) => {
        const target = event.target.closest("[data-disable-user]");
        if (!target || !window.confirm("确定要禁用该用户吗？")) return;
        const result = await api("/api/v1/admin/user/disable", {
          method: "POST",
          body: JSON.stringify({ user_id: Number(target.dataset.disableUser) }),
        });
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) await workflow.load(1);
      });
      await workflow.load(1);
      return;
    }

    if (page === "admin-categories") {
      const form = document.getElementById("category-form");
      const categoryIdInput = document.getElementById("category-id");
      const categoryNameInput = document.getElementById("category-name");
      const formTitle = document.getElementById("category-form-title");
      const formMode = document.getElementById("category-form-mode");
      const submitButton = document.getElementById("category-submit-btn");
      const cancelButton = document.getElementById("category-cancel-btn");
      const summaryNode = document.getElementById("admin-category-summary");
      const tableNode = document.getElementById("admin-category-table");
      const paginationNode = document.getElementById("admin-category-pagination");
      const loadingNode = document.getElementById("admin-category-loading-state");
      const emptyNode = document.getElementById("admin-category-empty-state");
      const errorNode = document.getElementById("admin-category-error-state");
      const retryButton = document.getElementById("admin-category-retry-btn");
      const stateNodes = { loadingNode, emptyNode, errorNode };

      function resetCategoryForm() {
        form.reset();
        categoryIdInput.value = "";
        formMode.value = "create";
        formTitle.textContent = "创建分类";
        submitButton.textContent = "创建分类";
        cancelButton.classList.add("d-none");
      }

      async function loadCategories(pageNo = 1) {
        toggleWorkflowState(stateNodes, "loading");
        const result = await api(`/api/v1/admin/category/list?page=${pageNo}&page_size=20`);
        if (!result.ok) {
          clearNode(tableNode);
          clearNode(paginationNode);
          setSummaryText(summaryNode, result.data.message || "分类列表加载失败");
          toggleWorkflowState(stateNodes, "error");
          return;
        }
        const data = result.data.data;
        setSummaryText(summaryNode, `共 ${data.total} 个分类，分类名需保持 2-10 位且不重复。`);
        if (!data.list.length) {
          renderEmptyState(tableNode, emptyNode, "暂无分类，可先创建第一个分类。");
          clearNode(paginationNode);
          toggleWorkflowState(stateNodes, "empty");
          return;
        }
        toggleWorkflowState(stateNodes, "ready");
        renderTable("admin-category-table", ["名称", "创建时间", "文章数量", "操作"], data.list.map((item) => [
          item.name,
          item.create_time,
          item.article_count,
          `<div class="d-flex gap-2">
            <button class="btn btn-sm btn-outline-primary" type="button" data-edit-category="${item.id}" data-category-name="${encodeText(item.name)}">编辑</button>
            <button class="btn btn-sm btn-outline-danger" type="button" data-delete-category="${item.id}">删除</button>
          </div>`,
        ]), "暂无分类");
        renderPagination(paginationNode, data, loadCategories);
      }

      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        submitButton.disabled = true;
        submitButton.textContent = formMode.value === "edit" ? "正在保存..." : "正在创建...";
        const payload = Object.fromEntries(new FormData(form).entries());
        const path = formMode.value === "edit" ? "/api/v1/admin/category/edit" : "/api/v1/admin/category/create";
        const result = await api(path, { method: "POST", body: JSON.stringify(payload) });
        submitButton.disabled = false;
        submitButton.textContent = formMode.value === "edit" ? "保存修改" : "创建分类";
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) {
          resetCategoryForm();
          await loadCategories(1);
        }
      });

      cancelButton.addEventListener("click", resetCategoryForm);
      retryButton.addEventListener("click", () => loadCategories(1));
      tableNode.addEventListener("click", async (event) => {
        const editTarget = event.target.closest("[data-edit-category]");
        if (editTarget) {
          categoryIdInput.value = editTarget.dataset.editCategory;
          categoryNameInput.value = decodeText(editTarget.dataset.categoryName);
          formMode.value = "edit";
          formTitle.textContent = "编辑分类";
          submitButton.textContent = "保存修改";
          cancelButton.classList.remove("d-none");
          return;
        }
        const deleteTarget = event.target.closest("[data-delete-category]");
        if (!deleteTarget || !window.confirm("确定要删除该分类吗？")) return;
        const result = await api("/api/v1/admin/category/delete", {
          method: "POST",
          body: JSON.stringify({ category_id: Number(deleteTarget.dataset.deleteCategory) }),
        });
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) {
          if (categoryIdInput.value === deleteTarget.dataset.deleteCategory) resetCategoryForm();
          await loadCategories(1);
        }
      });

      resetCategoryForm();
      await loadCategories(1);
      return;
    }

    if (page === "admin-comments") {
      const workflow = await initAdminListWorkflow({
        path: "/api/v1/admin/comment/list",
        formId: "admin-comment-search",
        summaryId: "admin-comment-summary",
        tableId: "admin-comment-table",
        paginationId: "admin-comment-pagination",
        loadingId: "admin-comment-loading-state",
        emptyId: "admin-comment-empty-state",
        errorId: "admin-comment-error-state",
        retryId: "admin-comment-retry-btn",
        pageSize: 10,
        emptyMessage: "当前筛选条件下暂无评论。",
        errorSummary: "评论列表加载失败",
        headers: ["评论内容", "作者", "文章", "时间", "操作"],
        buildSummary: (data, filters) => `共 ${data.total} 条评论${filters.keyword ? `，文章关键词"${filters.keyword}"` : ""}`,
        buildRows: (items) => items.map((item) => [
          item.content,
          item.username,
          item.article_title,
          item.create_time,
          `<button class="btn btn-sm btn-outline-danger" type="button" data-delete-comment="${item.id}">删除</button>`,
        ]),
      });
      workflow.tableNode.addEventListener("click", async (event) => {
        const target = event.target.closest("[data-delete-comment]");
        if (!target || !window.confirm("确定要删除这条评论吗？删除后无法恢复。")) return;
        const result = await api("/api/v1/comment/delete", {
          method: "POST",
          body: JSON.stringify({ comment_id: Number(target.dataset.deleteComment) }),
        });
        showToast(result.data.message, result.ok ? "success" : "danger");
        if (result.ok) await workflow.load(1);
      });
      await workflow.load(1);
      return;
    }

    if (page === "admin-audits") {
      const workflow = await initAdminListWorkflow({
        path: "/api/v1/admin/audit/list",
        formId: "admin-audit-filter",
        summaryId: "admin-audit-summary",
        tableId: "admin-audit-table",
        paginationId: "admin-audit-pagination",
        loadingId: "admin-audit-loading-state",
        emptyId: "admin-audit-empty-state",
        errorId: "admin-audit-error-state",
        retryId: "admin-audit-retry-btn",
        resetId: "admin-audit-reset-btn",
        pageSize: 10,
        emptyMessage: "当前筛选条件下暂无审计记录。",
        errorSummary: "审计列表加载失败",
        headers: ["事件", "操作者", "结果", "IP", "时间"],
        buildSummary: (data, filters) => {
          const conditions = [];
          if (filters.actor_id) conditions.push(`Actor ${filters.actor_id}`);
          if (filters.event_type) conditions.push(`事件 ${filters.event_type}`);
          if (filters.start_time) conditions.push(`开始 ${filters.start_time}`);
          if (filters.end_time) conditions.push(`结束 ${filters.end_time}`);
          return `共 ${data.total} 条审计记录${conditions.length ? `，筛选：${conditions.join(" / ")}` : ""}`;
        },
        buildRows: (items) => items.map((item) => [
          item.event_type,
          item.actor_id || "-",
          item.result,
          item.ip || "-",
          item.created_at,
        ]),
      });
      await workflow.load(1);
    }
  }

  bindAuthForms();
  bindLogout();
  loadCurrentUser().then((user) => {
    if (page === "index") initIndex();
    if (page === "article-detail") initArticleDetail(user);
    if (page === "profile") initProfile();
    if (page === "publish") initPublish();
    if (page.startsWith("admin")) initAdmin();
  });
})();
