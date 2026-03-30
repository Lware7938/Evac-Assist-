const fs = require('fs');
const path = require('path');
const YAML = require('yaml');

function loadConfig(configPath) {
  const fullPath = path.resolve(configPath);

  if (!fs.existsSync(fullPath)) {
    throw new Error(`Config file not found: ${fullPath}`);
  }

  const raw = fs.readFileSync(fullPath, 'utf-8');
  const ext = path.extname(fullPath).toLowerCase();

  let config;
  if (ext === '.yaml' || ext === '.yml') {
    config = YAML.parse(raw);
  } else if (ext === '.json') {
    config = JSON.parse(raw);
  } else {
    throw new Error(`Unsupported config format: ${ext}. Use .yaml, .yml, or .json`);
  }

  validate(config);
  return config;
}

function validate(config) {
  if (!config.app?.name) throw new Error('Config must include app.name');
  if (!config.app?.url) throw new Error('Config must include app.url');
  if (!Array.isArray(config.flows) || config.flows.length === 0) {
    throw new Error('Config must include at least one flow with steps');
  }

  for (const flow of config.flows) {
    if (!flow.name) throw new Error('Each flow must have a name');
    if (!Array.isArray(flow.steps) || flow.steps.length === 0) {
      throw new Error(`Flow "${flow.name}" must have at least one step`);
    }
    for (const step of flow.steps) {
      if (!step.action) throw new Error(`Each step in flow "${flow.name}" must have an action`);
    }
  }
}

function listConfigs(configDir) {
  const dir = path.resolve(configDir || './configs');
  if (!fs.existsSync(dir)) return [];

  return fs.readdirSync(dir)
    .filter((f) => /\.(yaml|yml|json)$/.test(f))
    .map((f) => {
      const config = loadConfig(path.join(dir, f));
      return {
        file: f,
        app: config.app.name,
        url: config.app.url,
        flows: config.flows.length,
      };
    });
}

module.exports = { loadConfig, listConfigs };
