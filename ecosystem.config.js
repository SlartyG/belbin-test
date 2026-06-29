const path = require("path");

module.exports = {
  apps: [
    {
      name: "belbin-bot",
      script: path.join(__dirname, ".venv/bin/python"),
      args: "-m bot.main",
      cwd: __dirname,
      interpreter: "none",
      env_file: ".env",
      watch: false,
      max_memory_restart: "256M",
      restart_delay: 3000,
      max_restarts: 10,
    },
  ],
};
