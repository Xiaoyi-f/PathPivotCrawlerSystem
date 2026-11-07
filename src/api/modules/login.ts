import { ElMessage } from "element-plus";

import { Login } from "@/api/interface/index";
import authButtonList from "@/assets/json/authButtonList.json";
import authMenuList from "@/assets/json/authMenuList.json";

const ACCESS_TOKEN = "bqddxxwqmfncffacvbpkuxvwvqrhln";
/** MD5("123456") */
const PASSWORD_MD5 = "e10adc3949ba59abbe56e057f20f883e";

const ok = <T>(data: T) => Promise.resolve({ code: 200, data, msg: "成功" });

/**
 * @description 用户登录（本地 Mock，单一账号）
 */
export const loginApi = (params: Login.ReqLoginForm) => {
  const { username, password } = params;
  if (username === "admin" && password === PASSWORD_MD5) {
    return ok<Login.ResLogin>({ access_token: ACCESS_TOKEN });
  }
  ElMessage.error("用户名或密码错误");
  return Promise.reject({ code: 500, data: null, msg: "用户名或密码错误" });
};

/**
 * @description 获取菜单列表（本地）
 */
export const getAuthMenuListApi = () => {
  return ok(authMenuList.data as Menu.MenuOptions[]);
};

/**
 * @description 获取按钮权限（本地）
 */
export const getAuthButtonListApi = () => {
  return ok(authButtonList.data as Login.ResAuthButtons);
};

/**
 * @description 用户退出登录
 */
export const logoutApi = () => {
  return ok(null);
};
