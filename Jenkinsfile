pipeline {
    agent any

    options {
        timestamps()
    }

    environment {
        IMAGE_NAME = 'assignment-portal'
        COMPOSE_PROJECT = 'devopslabmid'
        DATA_VOLUME = 'devopslabmid_portal_data'
        PORTAL_URL = 'http://127.0.0.1:5000/health'
        DOCKERHUB_CREDS = 'dockerhub-creds'
        DOCKERHUB_REPO = 'hsnain035/assignment-submission-portal'
    }

    stages {
        stage('Tools Check') {
            steps {
                sh '''
                    docker version
                    docker compose version
                '''
            }
        }

        stage('Build') {
            steps {
                sh '''
                    COMMIT_SHORT=$(git rev-parse --short HEAD)
                    docker build \
                      -t ${IMAGE_NAME}:${BUILD_NUMBER} \
                      -t ${IMAGE_NAME}:${COMMIT_SHORT} \
                      .
                '''
            }
        }

        stage('Test with Docker') {
            steps {
                sh '''
                    COMMIT_SHORT=$(git rev-parse --short HEAD)
                    CID="portal-test-docker-${BUILD_NUMBER}"
                    docker run --name "${CID}" \
                      -e DATA_DIR=/tmp/test_data \
                      ${IMAGE_NAME}:${COMMIT_SHORT} \
                      pytest -v --junitxml=/tmp/junit-docker.xml test_app.py
                    RC=$?
                    docker cp "${CID}:/tmp/junit-docker.xml" "${WORKSPACE}/junit-docker.xml" 2>/dev/null || true
                    docker rm -f "${CID}" 2>/dev/null || true
                    exit ${RC}
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                sh '''
                    docker compose -p ${COMPOSE_PROJECT} run --rm \
                      test pytest -v --junitxml=/tmp/junit-compose.xml test_app.py
                '''
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    docker volume inspect ${DATA_VOLUME} >/dev/null 2>&1 || docker volume create ${DATA_VOLUME}
                    docker compose -p ${COMPOSE_PROJECT} up -d --build portal
                '''
            }
        }

        stage('Bonus: Push Image') {
            when {
                expression { env.DOCKERHUB_REPO?.trim() }
            }
            steps {
                sh '''
                    COMMIT_SHA=$(git rev-parse HEAD)
                    docker tag ${IMAGE_NAME}:${BUILD_NUMBER} ${DOCKERHUB_REPO}:${COMMIT_SHA}
                '''
                withCredentials([usernamePassword(credentialsId: "${DOCKERHUB_CREDS}", usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh '''
                        echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
                        docker push ${DOCKERHUB_REPO}:$(git rev-parse HEAD)
                        docker logout
                    '''
                }
            }
        }

        stage('Bonus: Health Check') {
            steps {
                sh '''
                    for i in $(seq 1 20); do
                        if curl -fsS "${PORTAL_URL}" >/dev/null; then
                            echo "Portal is healthy."
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "Portal health check failed."
                    exit 1
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'junit-*.xml'
            sh '''
                docker rm -f portal-test-docker-${BUILD_NUMBER} 2>/dev/null || true
                docker compose -p ${COMPOSE_PROJECT} rm -f test 2>/dev/null || true
            '''
        }
    }
}
