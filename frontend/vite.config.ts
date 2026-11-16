import {defineConfig} from 'vite';
export default defineConfig({server:{proxy:{'/health':'http://127.0.0.1:8000','/tts':'http://127.0.0.1:8000','/kb':'http://127.0.0.1:8000','/qa':'http://127.0.0.1:8000','/library':'http://127.0.0.1:8000','/admin':'http://127.0.0.1:8000'}}});
