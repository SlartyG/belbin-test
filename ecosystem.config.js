module.exports = {
  apps: [
    {
      name: "belbin-bot",
      script: "/Users/aleksandrveselov/Тест Белбина/.venv/bin/python",
      args: "-m bot.main",
      cwd: "/Users/aleksandrveselov/Тест Белбина",
      interpreter: "none",
      env: {
        BOT_TOKEN: "8654349706:AAHfn88XsE56hj33Ja9yOkxTOqSgwU-rMDY",
      },
      watch: false,
      max_memory_restart: "256M",
      restart_delay: 3000,
      max_restarts: 10,
    },
  ],
};
