<template>
  <div class="login-container flx-center">
    <div class="bg-grid" />
    <div class="bg-glow glow-a" />
    <div class="bg-glow glow-b" />
    <div class="login-box">
      <SwitchDark class="dark" />
      <div class="login-left">
        <div class="brand-hero">
          <div class="brand-name">JobsTrack</div>
          <div class="brand-sub">Crawler Control Plane</div>
          <p class="brand-desc">多源自动爬取 · MongoDB 原始沉淀 · 清洗映射 · MySQL 结构化入库</p>
          <div class="hero-flow">
            <span>Source</span>
            <i />
            <span>Crawl</span>
            <i />
            <span>Mongo</span>
            <i />
            <span>Clean</span>
            <i />
            <span>MySQL</span>
          </div>
        </div>
      </div>
      <div class="login-form">
        <div class="login-logo">
          <img class="login-icon" src="@/assets/images/logo.png" alt="" />
          <h2 class="logo-text">JobsTrack</h2>
        </div>
        <LoginForm />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts" name="login">
import SwitchDark from "@/components/SwitchDark/index.vue";

import LoginForm from "./components/LoginForm.vue";
</script>

<style scoped lang="scss">
@use "./index";
</style>
