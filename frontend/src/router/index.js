import {createRouter,createWebHistory} from "vue-router";
import {getToken} from "../stores/auth";
import Login from "../views/LoginView.vue";
import Register from "../views/RegisterView.vue";
import Records from "../views/RecordsView.vue";
import Stats from "../views/StatsView.vue";
import Budget from "../views/BudgetView.vue";
import Categories from "../views/CategoriesView.vue";
import RecordForm from "../views/RecordFormView.vue";
const routes=[
  {path:"/login",component:Login},
  {path:"/register",component:Register},
  {path:"/records",component:Records,meta:{auth:true}},
  {path:"/records/new",component:RecordForm,meta:{auth:true}},
  {path:"/records/:id/edit",component:RecordForm,meta:{auth:true}},
  {path:"/stats",component:Stats,meta:{auth:true}},
  {path:"/budget",component:Budget,meta:{auth:true}},
  {path:"/categories",component:Categories,meta:{auth:true}},
  {path:"/:pathMatch(.*)*",redirect:"/records"}
];
const r=createRouter({history:createWebHistory(),routes,scrollBehavior:()=>({top:0})});
r.beforeEach(to=>{
  const loggedIn=!!getToken();
  if(to.meta.auth&&!loggedIn)return "/login";
  if((to.path==="/login"||to.path==="/register")&&loggedIn)return "/records";
});
// 退出后按浏览器返回键时，页面可能从往返缓存（bfcache）直接恢复而不重新执行路由守卫；
// 在 pageshow 时再次核对登录态，确保受保护页面不会以旧状态重新出现。
if(typeof window!=="undefined"){
  window.addEventListener("pageshow",()=>{
    if(r.currentRoute.value.meta.auth&&!getToken())r.replace("/login");
  });
}
export default r;
