#!/usr/bin/env node

const yargs = require('yargs');
const chalk = require('chalk');
const path = require('path');
const DemoRecorder = require('./recorder');
const { loadConfig, listConfigs } = require('./config-loader');

yargs
  .scriptName('demo-video')
  .usage('$0 <command> [options]')

  .command(
    'record <config>',
    'Record a demo video from a YAML/JSON config',
    (y) => {
      y.positional('config', {
        describe: 'Path to the demo config file (.yaml or .json)',
        type: 'string',
      })
        .option('flow', {
          alias: 'f',
          describe: 'Run only a specific flow by name',
          type: 'string',
        })
        .option('headed', {
          describe: 'Run browser in headed mode (visible window)',
          type: 'boolean',
          default: false,
        })
        .option('output', {
          alias: 'o',
          describe: 'Output directory for videos',
          type: 'string',
        });
    },
    async (argv) => {
      try {
        console.log(chalk.blue.bold('\n  Demo Video Generator\n'));

        const config = loadConfig(argv.config);

        if (argv.headed) {
          config.settings = config.settings || {};
          config.settings.headless = false;
        }
        if (argv.output) {
          config.settings = config.settings || {};
          config.settings.outputDir = argv.output;
        }

        let flows = config.flows;
        if (argv.flow) {
          flows = flows.filter((f) => f.name === argv.flow);
          if (flows.length === 0) {
            console.error(chalk.red(`Flow "${argv.flow}" not found. Available flows:`));
            config.flows.forEach((f) => console.log(`  - ${f.name}`));
            process.exit(1);
          }
        }

        for (const flow of flows) {
          console.log(chalk.green(`\n▶ Flow: ${flow.name}`));
          if (flow.description) console.log(chalk.gray(`  ${flow.description}`));

          const recorder = new DemoRecorder(config);
          await recorder.start();
          await recorder.runSteps(flow.steps);
          await recorder.stop();

          console.log(chalk.green(`✓ Flow "${flow.name}" completed\n`));
        }

        console.log(chalk.blue.bold('All recordings complete!\n'));
      } catch (err) {
        console.error(chalk.red(`\nError: ${err.message}\n`));
        process.exit(1);
      }
    }
  )

  .command(
    'list [dir]',
    'List available demo configs',
    (y) => {
      y.positional('dir', {
        describe: 'Directory containing config files',
        type: 'string',
        default: './configs',
      });
    },
    (argv) => {
      const configs = listConfigs(argv.dir);
      if (configs.length === 0) {
        console.log(chalk.yellow('No demo configs found.'));
        return;
      }
      console.log(chalk.blue.bold('\nAvailable Demo Configs:\n'));
      configs.forEach((c) => {
        console.log(`  ${chalk.green(c.file)}`);
        console.log(`    App:   ${c.app}`);
        console.log(`    URL:   ${c.url}`);
        console.log(`    Flows: ${c.flows}\n`);
      });
    }
  )

  .command(
    'init',
    'Generate a starter config template',
    () => {},
    () => {
      const template = `# Demo Video Configuration
# Edit this file to define your app's demo flows

app:
  name: "My App"
  url: "https://myapp.com"

settings:
  viewport:
    width: 1280
    height: 720
  headless: true
  slowMo: 50
  stepDelay: 1500
  initialWait: 2000
  outputDir: "./output"

flows:
  - name: "Main Demo"
    description: "Walk through the core features"
    steps:
      - action: navigate
        url: "https://myapp.com"
        description: "Open the homepage"
        overlay: "Welcome to My App"

      - action: click
        selector: "#get-started"
        description: "Click Get Started"
        overlay: "Getting started is easy"

      - action: type
        selector: "#email"
        text: "demo@example.com"
        description: "Enter email"

      - action: click
        selector: "button[type=submit]"
        description: "Submit the form"

      - action: wait
        duration: 3000
        description: "Wait for page load"

      - action: scroll
        pixels: 500
        description: "Scroll down to see features"
`;
      console.log(template);
      console.log(chalk.gray('Copy the above into a .yaml file in the configs/ directory.'));
    }
  )

  .demandCommand(1, 'You need to specify a command')
  .help()
  .argv;
