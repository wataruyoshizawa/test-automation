import http from 'k6/http';
import { sleep } from 'k6';

export default function () {
  http.get('http://10.9.4.248/management/admin/Login/survey');
  sleep(1); // 1秒待ってから次のリクエスト
}
